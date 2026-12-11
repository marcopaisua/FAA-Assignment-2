"""Train and tune PPO on the shared development seed range."""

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
from ppo.train import train
from tuning.common import (
    INITIAL_SEEDS,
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
    p.add_argument('--steps', type=int, default=600000, help='Training decisions per configuration')
    p.add_argument('--training-seed', type=int, default=11)
    p.add_argument('--output', type=Path, help='New results JSON file')
    p.add_argument('--smoke', action='store_true', help='Run a tiny workflow check, not an evaluation')
    p.add_argument('--difficulty', choices=('standard', 'hard'), default='standard')
    args = p.parse_args()
    if args.steps < 1 or args.training_seed < 0:
        p.error('Training steps must be positive and training seed non-negative')
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    output = args.output or ROOT / 'tuning' / 'results' / f'ppo-{stamp}.json'
    if output.exists():
        p.error(f'Output already exists: {output}')
    cap, max_ticks = (1, 5000) if args.smoke else (WAVE_CAP, MAX_STEPS)
    seeds = INITIAL_SEEDS[:2] if args.smoke else INITIAL_SEEDS
    torch.set_num_threads(1)
    started = time.monotonic()
    data = {
        'metadata': {
            'created_at': datetime.now().astimezone().isoformat(),
            'agent': 'ppo',
            'difficulty': args.difficulty,
            'method': 'selected game logic, deterministic PPO; one decision per three ticks',
            'fps': 30,
            'wave_cap_cleared': cap,
            'max_steps': max_ticks,
            'smoke': args.smoke,
            'python': platform.python_version(),
            'numpy': np.__version__,
            'torch': torch.__version__,
            'stable_baselines3': stable_baselines3.__version__,
            'seed_group': 'development',
            'seeds': list(seeds),
        }
    }
    # Run-specific folder preserves each candidate and its training settings.
    model_dir = ROOT / 'models' / f'ppo-tuning-{stamp}'
    model_dir.mkdir(parents=True, exist_ok=False)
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
        result = evaluate(model_path, seeds, cap, max_ticks, f'Candidate {i}', args.difficulty)
        result['configuration'].update(config)
        result['configuration']['sha256'] = hashlib.sha256(model_path.read_bytes()).hexdigest()
        screened.append(result)
    # Select the best model on the screening games.
    screened.sort(key=rank_key)
    selected = screened[0]['configuration']['model']
    data['screening'] = {'seeds': list(seeds), 'candidates': screened}
    data['selected_model'] = selected

    data['metadata']['elapsed_seconds'] = time.monotonic() - started
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(f'Results saved: {output}', flush=True)


if __name__ == '__main__':
    main()
