"""Train a PPO policy on the reference game. Run with python -m ppo.train."""

import argparse
import json
import math
from pathlib import Path

import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback

from ppo.environment import InvadersEnv

DEFAULT_MODEL = Path('checkpoints/ppo.zip')


class Progress(BaseCallback):
    """Print periodic progress while Stable-Baselines3 collects game decisions."""

    def __init__(self, total):
        super().__init__()
        self.total = total
        self.last = 0

    def _on_step(self):
        if self.num_timesteps - self.last >= 20000:
            self.last = self.num_timesteps
            print(f'Training: {self.num_timesteps:,}/{self.total:,} decisions', flush=True)
        return True


def train(
    output, *, steps=600000, seed=11, learning_rate=0.0003, gamma=0.995, entropy=0.01, hidden=64, difficulty='standard'
):
    """Train a model and save it alongside its settings without replacing existing files."""
    output = Path(output)
    if output.suffix != '.zip':
        raise ValueError('Model output must end in .zip')
    if output.exists() or output.with_suffix('.json').exists():
        raise FileExistsError(f'Model or settings file already exists for: {output}')
    if (
        steps < 1
        or seed < 0
        or hidden < 1
        or not all(math.isfinite(x) for x in (learning_rate, gamma, entropy))
        or not 0 < learning_rate
        or not 0 < gamma <= 1
        or entropy < 0
    ):
        raise ValueError('Invalid training settings')
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    env = InvadersEnv(difficulty=difficulty)
    model = PPO(
        'MlpPolicy',
        env,
        seed=seed,
        learning_rate=learning_rate,
        gamma=gamma,
        n_steps=1024,
        batch_size=128,
        n_epochs=5,
        ent_coef=entropy,
        policy_kwargs={'net_arch': dict(pi=[hidden, hidden], vf=[hidden, hidden])},
        device='cpu',
    )
    # PPO completes whole rollouts, so the actual count can exceed the requested budget.
    print(f'Training PPO for at least {steps:,} decisions (whole PPO rollouts).', flush=True)
    model.learn(total_timesteps=steps, callback=Progress(steps))
    model.save(output)
    config = {
        'requested_decisions': steps,
        'actual_decisions': model.num_timesteps,
        'training_seed': seed,
        'difficulty': difficulty,
        'game_seeds': '0-999',
        'learning_rate': learning_rate,
        'gamma': gamma,
        'entropy': entropy,
        'hidden_layers': [hidden, hidden],
        'rollout': 1024,
        'batch_size': 128,
        'epochs': 5,
        'wave_cap': 50,
        'max_ticks': 200000,
        'fps': 30,
        'decision_interval': 3,
    }
    metadata_path = output.with_suffix('.json')
    with metadata_path.open('x') as stream:
        json.dump(config, stream, indent=2)
        stream.write('\n')
    print(f'Saved model: {output}\nSaved settings: {metadata_path}', flush=True)
    env.close()
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_MODEL)
    parser.add_argument('--steps', type=int, default=600000)
    parser.add_argument('--seed', type=int, default=11)
    parser.add_argument('--learning-rate', type=float, default=0.0003)
    parser.add_argument('--gamma', type=float, default=0.995)
    parser.add_argument('--entropy', type=float, default=0.01)
    parser.add_argument('--hidden', type=int, default=64)
    parser.add_argument('--difficulty', choices=('standard', 'hard'), default='standard')
    args = parser.parse_args()
    try:
        train(
            args.output,
            steps=args.steps,
            seed=args.seed,
            learning_rate=args.learning_rate,
            gamma=args.gamma,
            entropy=args.entropy,
            hidden=args.hidden,
            difficulty=args.difficulty,
        )
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
