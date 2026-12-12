"""Train a PPO policy on the reference game."""

import argparse
import json
import math
from pathlib import Path

import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback

from ppo.environment import InvadersEnv
from ppo.observation import DECISION_INTERVAL

DEFAULT_MODEL = Path('models/ppo.zip')
DEFAULT_STEPS = 400_000
DEFAULT_SEED = 11
DEFAULT_LEARNING_RATE = 0.0003
DEFAULT_GAMMA = 0.995
DEFAULT_ENTROPY = 0.01
DEFAULT_HIDDEN_SIZE = 64
ROLLOUT_STEPS = 1024
BATCH_SIZE = 128
OPTIMIZATION_EPOCHS = 5
PROGRESS_INTERVAL = 20_000


class Progress(BaseCallback):
    """Print periodic progress while Stable-Baselines3 collects game decisions."""

    def __init__(self, total_steps):
        super().__init__()
        self.total_steps = total_steps
        self.last = 0

    def _on_step(self):
        if self.num_timesteps - self.last >= PROGRESS_INTERVAL:
            self.last = self.num_timesteps
            print(
                f'Training: {self.num_timesteps:,}/{self.total_steps:,} decisions',
                flush=True,
            )
        return True


def train(
    output,
    *,
    steps=DEFAULT_STEPS,
    seed=DEFAULT_SEED,
    learning_rate=DEFAULT_LEARNING_RATE,
    gamma=DEFAULT_GAMMA,
    entropy=DEFAULT_ENTROPY,
    hidden=DEFAULT_HIDDEN_SIZE,
    difficulty='standard',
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
    try:
        model = PPO(
            'MlpPolicy',
            env,
            seed=seed,
            learning_rate=learning_rate,
            gamma=gamma,
            n_steps=ROLLOUT_STEPS,
            batch_size=BATCH_SIZE,
            n_epochs=OPTIMIZATION_EPOCHS,
            ent_coef=entropy,
            policy_kwargs={
                'net_arch': {
                    'pi': [hidden, hidden],
                    'vf': [hidden, hidden],
                }
            },
            device='cpu',
        )

        # PPO completes whole rollouts, so the actual count can exceed the requested budget.
        print(f'Training PPO for at least {steps:,} decisions (whole PPO rollouts).', flush=True)
        model.learn(total_timesteps=steps, callback=Progress(steps))
        model.save(output)
        config = build_metadata(
            model,
            steps=steps,
            seed=seed,
            learning_rate=learning_rate,
            gamma=gamma,
            entropy=entropy,
            hidden=hidden,
            difficulty=difficulty,
        )
        save_metadata(output, config)
    finally:
        env.close()

    print(f'Saved model: {output}\nSaved settings: {output.with_suffix(".json")}', flush=True)
    return config


def build_metadata(model, *, steps, seed, learning_rate, gamma, entropy, hidden, difficulty):
    """Collect the settings needed to reproduce this training run."""
    return {
        'requested_decisions': steps,
        'actual_decisions': model.num_timesteps,
        'maximum_game_ticks': steps * DECISION_INTERVAL,
        'training_seed': seed,
        'difficulty': difficulty,
        'game_seeds': '0-999',
        'learning_rate': learning_rate,
        'gamma': gamma,
        'entropy': entropy,
        'hidden_layers': [hidden, hidden],
        'rollout': ROLLOUT_STEPS,
        'batch_size': BATCH_SIZE,
        'epochs': OPTIMIZATION_EPOCHS,
        'wave_cap': 50,
        'max_ticks': 200_000,
        'fps': 30,
        'decision_interval': 3,
    }


def save_metadata(model_path, config):
    """Write run settings next to the model without replacing an existing file."""
    metadata_path = model_path.with_suffix('.json')
    with metadata_path.open('x') as stream:
        json.dump(config, stream, indent=2)
        stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_MODEL)
    parser.add_argument(
        '--steps',
        type=int,
        default=DEFAULT_STEPS,
        help=f'PPO decisions (each advances up to {DECISION_INTERVAL} game ticks)',
    )
    parser.add_argument('--seed', type=int, default=DEFAULT_SEED)
    parser.add_argument('--learning-rate', type=float, default=DEFAULT_LEARNING_RATE)
    parser.add_argument('--gamma', type=float, default=DEFAULT_GAMMA)
    parser.add_argument('--entropy', type=float, default=DEFAULT_ENTROPY)
    parser.add_argument('--hidden', type=int, default=DEFAULT_HIDDEN_SIZE)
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
