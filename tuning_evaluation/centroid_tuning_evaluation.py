"""Tune the centroid controller with paired development seeds and a separate development check."""

import argparse
import hashlib
import itertools
import json
import math
import os
import platform
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

# Permit `python tuning_evaluation/centroid_tuning_evaluation.py` from the repository root.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from agents.centroid_agent import choose_action
from hard_game import game_class
from tuning_evaluation.common import INITIAL_SEEDS, REFINEMENT_SEEDS, DEVELOPMENT_CHECK_SEEDS, FPS, WAVE_CAP, MAX_STEPS

SHOOT_DISTANCES = (1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6)
TOLERANCES = (0.3, 0.5, 0.7)
WEIGHTS = (1.0, 2.0, 4.0, None)  # None means equal weights.


def initial_grid():
    """Try every combination in the initial parameter grid."""
    return list(itertools.product(SHOOT_DISTANCES, TOLERANCES, WEIGHTS))


def refinement_grid(top):
    """Explore nearby distances and tolerances around the leading configurations."""
    configs = set()
    for distance, tolerance, weight in top:
        for d, t in itertools.product((-0.1, 0, 0.1), repeat=2):
            new_distance, new_tolerance = round(distance + d, 4), round(tolerance + t, 4)
            if new_distance > 0 and new_tolerance >= 0:
                configs.add((new_distance, new_tolerance, weight))
    return sorted(configs, key=config_key)


def config_key(config):
    distance, tolerance, weight = config
    return (distance, tolerance, -1 if weight is None else weight)


def config_dict(config):
    return dict(shoot_distance=config[0], centroid_tolerance=config[1], weight_offset=config[2])


def run_game(config, seed, wave_cap, max_steps, difficulty='standard'):
    """Run one seeded game using the professor's logic and the chosen controller."""
    game = game_class(difficulty)(seed=seed, fps=FPS)
    moves = shots = 0
    for step in range(1, max_steps + 1):
        state = game.get_state()
        action = choose_action(state, *config)
        if action:
            if action not in state['valid_actions']:
                raise RuntimeError(f'Illegal action {action} for seed {seed}')
            if action['action'] == 'move':
                game.move_player(action['direction'])
                moves += 1
            elif action['action'] == 'shoot':
                game.shoot_laser()
                shots += 1
            else:
                raise RuntimeError(f'Unexpected action {action}')
        game.update(1 / FPS)
        if game.game_over or game.wave >= wave_cap + 1:
            break
    ending = 'game_over' if game.game_over else 'wave_cap' if game.wave >= wave_cap + 1 else 'step_limit'
    return dict(
        seed=seed,
        score=game.score,
        waves_cleared=game.wave - 1,
        lives_lost=3 - game.lives,
        steps=step,
        moves=moves,
        shots=shots,
        ending=ending,
    )


def summarise(config, games):
    capped = [g for g in games if g['ending'] == 'wave_cap']

    def stats(key):
        values = [g[key] for g in games]
        return {
            'mean': statistics.mean(values),
            'sd': statistics.stdev(values) if len(values) > 1 else 0,
            'min': min(values),
            'max': max(values),
        }

    return {
        'configuration': config_dict(config),
        'games': games,
        'summary': {
            'runs': len(games),
            'capped': len(capped),
            'cap_rate': len(capped) / len(games),
            'game_over': sum(g['ending'] == 'game_over' for g in games),
            'step_limit': sum(g['ending'] == 'step_limit' for g in games),
            'no_lives_lost': sum(g['lives_lost'] == 0 for g in games),
            'mean_capped_steps': statistics.mean(g['steps'] for g in capped) if capped else None,
            **{key: stats(key) for key in ('score', 'waves_cleared', 'lives_lost', 'steps', 'moves', 'shots')},
        },
    }


def rank_key(result):
    """Prefer reaching the cap, then fewer lives lost and faster capped runs."""
    s = result['summary']
    capped_steps = s['mean_capped_steps'] if s['mean_capped_steps'] is not None else math.inf
    config = result['configuration']
    return (
        -s['cap_rate'],
        s['lives_lost']['mean'],
        capped_steps,
        config_key((config['shoot_distance'], config['centroid_tolerance'], config['weight_offset'])),
    )


def evaluate_stage(pool, name, configs, seeds, wave_cap, max_steps, difficulty='standard'):
    """Evaluate all configurations on the same seeds and return ranked results."""
    total = len(configs) * len(seeds)
    print(f'{name}: {len(configs)} configurations × {len(seeds)} seeds = {total} games', flush=True)
    grouped = {config: [] for config in configs}
    futures = {
        pool.submit(run_game, config, seed, wave_cap, max_steps, difficulty): config
        for config in configs
        for seed in seeds
    }
    for done, future in enumerate(as_completed(futures), 1):
        grouped[futures[future]].append(future.result())
        if done == total or done % max(1, total // 100) == 0:
            bar = '#' * (done * 30 // total) + '-' * (30 - done * 30 // total)
            print(
                f'\r{name}: [{bar}] {done}/{total} ({done / total:.0%})', end='\n' if done == total else '', flush=True
            )
    return sorted((summarise(c, sorted(grouped[c], key=lambda x: x['seed'])) for c in configs), key=rank_key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=max(1, min(4, os.cpu_count() or 1)))
    parser.add_argument('--output', type=Path, help='New JSON file; existing files are never overwritten')
    parser.add_argument('--smoke', action='store_true', help='Run a tiny workflow check, not an evaluation')
    parser.add_argument('--difficulty', choices=('standard', 'hard'), default='standard')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    out = (
        args.output
        or ROOT
        / 'tuning_evaluation'
        / 'results'
        / f'centroid-tuning-evaluation-{datetime.now().strftime("%Y%m%d-%H%M%S-%f")}.json'
    )
    if out.exists():
        parser.error(f'Output already exists: {out}')
    initial = initial_grid()
    initial_seeds, refinement_seeds, check_seeds = INITIAL_SEEDS, REFINEMENT_SEEDS, DEVELOPMENT_CHECK_SEEDS
    cap, max_steps, finalists = WAVE_CAP, MAX_STEPS, 5
    if args.smoke:
        initial = [(1.2, 0.3, 1.0), (1.4, 0.5, None)]
        initial_seeds, refinement_seeds, check_seeds = (
            INITIAL_SEEDS[:1],
            REFINEMENT_SEEDS[:1],
            DEVELOPMENT_CHECK_SEEDS[:1],
        )
        cap, max_steps, finalists = 1, 5000, 1
    start = time.monotonic()
    print(f'Output after all stages: {out}', flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        first = evaluate_stage(pool, 'Initial', initial, initial_seeds, cap, max_steps, args.difficulty)
        top = [
            (
                x['configuration']['shoot_distance'],
                x['configuration']['centroid_tolerance'],
                x['configuration']['weight_offset'],
            )
            for x in first[:finalists]
        ]
        refined = evaluate_stage(
            pool, 'Refinement', refinement_grid(top), refinement_seeds, cap, max_steps, args.difficulty
        )
        winner = refined[0]['configuration']
        winner_tuple = (winner['shoot_distance'], winner['centroid_tolerance'], winner['weight_offset'])
        final = evaluate_stage(pool, 'Development check', [winner_tuple], check_seeds, cap, max_steps, args.difficulty)[
            0
        ]
    files = (
        'tuning_evaluation/centroid_tuning_evaluation.py',
        'tuning_evaluation/common.py',
        'agents/centroid_agent.py',
        'professor_interface/server/logic.py',
    )
    if args.difficulty == 'hard':
        files += ('hard_game/__init__.py', 'hard_game/logic.py')
    data = {
        'metadata': {
            'created_at': datetime.now().astimezone().isoformat(),
            'smoke': args.smoke,
            'difficulty': args.difficulty,
            'method': 'direct reference game logic; one action then one 1/30 second tick; no websocket',
            'fps': FPS,
            'wave_cap_cleared': cap,
            'max_steps': max_steps,
            'workers': args.workers,
            'python': platform.python_version(),
            'numpy': np.__version__,
            'platform': platform.platform(),
            'elapsed_seconds': time.monotonic() - start,
            'sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in files},
            'seed_sets': {'initial': initial_seeds, 'refinement': refinement_seeds, 'development_check': check_seeds},
            'ranking': 'highest cap rate; lowest mean lives lost; lowest mean ticks among capped games; configuration order breaks exact ties',
        },
        'initial': first,
        'selected_for_refinement': [config_dict(c) for c in top],
        'refinement': refined,
        'best_configuration': winner,
        'development_check': final,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(f'Best: {winner}\nResults saved to {out}', flush=True)


if __name__ == '__main__':
    main()
