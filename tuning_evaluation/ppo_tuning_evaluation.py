"""Tune or evaluate PPO on the shared seed ranges using the reference game logic."""

import argparse
import hashlib
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import numpy as np
import torch
import stable_baselines3
from stable_baselines3 import PPO
from ppo.environment import InvadersEnv
from ppo.train import DEFAULT_MODEL, train
from tuning_evaluation.common import (
    INITIAL_SEEDS,
    DEVELOPMENT_CHECK_SEEDS,
    FINAL_COMPARISON_SEEDS,
    WAVE_CAP,
    MAX_STEPS,
    summarise,
    rank_key,
)


# Each entry is one complete configuration; edit this list to change the tuning candidates.
PPO_CONFIGURATIONS = (
    {'gamma': 0.995, 'learning_rate': 0.0003},
    {'gamma': 0.990, 'learning_rate': 0.0003},
    {'gamma': 0.995, 'learning_rate': 0.0001},
)


def evaluate(model_path, seeds, cap, max_ticks, label, difficulty='standard'):
    """Run one deterministic game per seed and summarise the outcomes."""
    model = PPO.load(model_path, device='cpu')
    games = []
    for i, seed in enumerate(seeds, 1):
        env = InvadersEnv(seed_value=seed, wave_cap=cap, max_ticks=max_ticks, difficulty=difficulty)
        state, _ = env.reset()
        while True:
            action, _ = model.predict(state, deterministic=True)
            state, _, terminated, truncated, info = env.step(action)
            if terminated or truncated:
                break
        info['seed'] = seed
        info['agent_seed'] = None
        games.append(info)
        env.close()
        print(f'\r{label}: {i}/{len(seeds)} games', end='\n' if i == len(seeds) else '', flush=True)
    return summarise({'model': str(model_path)}, games)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model', type=Path, default=DEFAULT_MODEL, help='Model to evaluate (without --tune)')
    p.add_argument('--tune', action='store_true', help='Train and compare three small PPO configurations')
    p.add_argument('--final', action='store_true', help='Evaluate a fixed model on final-report seeds')
    p.add_argument('--steps', type=int, default=600000, help='Training decisions per configuration with --tune')
    p.add_argument('--training-seed', type=int, default=11)
    p.add_argument('--output', type=Path, help='New results JSON file')
    p.add_argument('--smoke', action='store_true', help='Run a tiny workflow check, not an evaluation')
    p.add_argument('--difficulty', choices=('standard', 'hard'), default='standard')
    args = p.parse_args()
    if args.final and (args.tune or args.smoke):
        p.error('Final evaluation cannot be combined with tuning or a smoke test')
    if args.steps < 1 or args.training_seed < 0:
        p.error('Training steps must be positive and training seed non-negative')
    if not args.tune and not args.model.is_file():
        p.error(f'Model not found: {args.model}')
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    output = args.output or ROOT / 'tuning_evaluation' / 'results' / f'ppo-{stamp}.json'
    if output.exists():
        p.error(f'Output already exists: {output}')
    cap, max_ticks = (1, 5000) if args.smoke else (WAVE_CAP, MAX_STEPS)
    seeds = FINAL_COMPARISON_SEEDS if args.final else DEVELOPMENT_CHECK_SEEDS
    seeds = seeds[:2] if args.smoke else seeds
    torch.set_num_threads(1)
    started = time.monotonic()
    data = {
        'metadata': {
            'created_at': datetime.now().astimezone().isoformat(),
            'agent': 'ppo',
            'difficulty': args.difficulty,
            'method': 'reference game logic, deterministic PPO; one decision per three ticks',
            'fps': 30,
            'wave_cap_cleared': cap,
            'max_steps': max_ticks,
            'smoke': args.smoke,
            'python': platform.python_version(),
            'numpy': np.__version__,
            'torch': torch.__version__,
            'stable_baselines3': stable_baselines3.__version__,
            'seed_group': 'final' if args.final else 'development',
            'seeds': list(seeds),
        }
    }
    if args.tune:
        # Run-specific folder preserves each candidate and its training settings.
        model_dir = ROOT / 'checkpoints' / f'ppo-tuning-{stamp}'
        model_dir.mkdir(parents=True, exist_ok=False)
        screening_seeds = INITIAL_SEEDS[:2] if args.smoke else INITIAL_SEEDS
        screened = []
        for i, settings in enumerate(PPO_CONFIGURATIONS, 1):
            model_path = model_dir / f'candidate-{i}.zip'
            print(f'Candidate {i}/{len(PPO_CONFIGURATIONS)}: {settings}', flush=True)
            config = train(
                model_path,
                steps=1024 if args.smoke else args.steps,
                seed=args.training_seed,
                difficulty=args.difficulty,
                **settings,
            )
            result = evaluate(model_path, screening_seeds, cap, max_ticks, f'Candidate {i}', args.difficulty)
            result['configuration'].update(config)
            result['configuration']['sha256'] = hashlib.sha256(model_path.read_bytes()).hexdigest()
            screened.append(result)
        # Select on the screening games; keep the later development check separate.
        screened.sort(key=rank_key)
        selected = screened[0]['configuration']['model']
        data['screening'] = {'seeds': list(screening_seeds), 'candidates': screened}
        data['selected_model'] = selected
        data['development_check'] = evaluate(selected, seeds, cap, max_ticks, 'Selected model', args.difficulty)
    else:
        data['model'] = str(args.model)
        data['model_sha256'] = hashlib.sha256(args.model.read_bytes()).hexdigest()
        settings_path = args.model.with_suffix('.json')
        if settings_path.is_file():
            data['training_settings'] = json.loads(settings_path.read_text())
        data['evaluation'] = evaluate(args.model, seeds, cap, max_ticks, 'Evaluation', args.difficulty)
    data['metadata']['elapsed_seconds'] = time.monotonic() - started
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(f'Results saved: {output}', flush=True)


if __name__ == '__main__':
    main()
