"""Connect a trained PPO policy to either Space Invaders server."""

import argparse
import asyncio
from pathlib import Path

import torch
from stable_baselines3 import PPO

from agents.base_agent import BaseAgent
from ppo.observation import ACTIONS, DECISION_INTERVAL, encode
from ppo.train import DEFAULT_MODEL


class PPOAgent(BaseAgent):
    """Use a trained policy to respond to public server observations."""

    def __init__(self, server_uri='ws://localhost:8765/ws', model_path=DEFAULT_MODEL):
        super().__init__(server_uri=server_uri)
        torch.set_num_threads(1)
        self.model = PPO.load(model_path, device='cpu')
        self.frame = 0

    async def deliberate(self):
        """Choose an available action every third state message."""
        state = self.current_state
        if not state or state.get('game_over'):
            return None
        frame = self.frame
        self.frame += 1
        if frame % DECISION_INTERVAL:
            return None
        action, _ = self.model.predict(encode(state), deterministic=True)
        command = ACTIONS[int(action)]
        return command if command in state['valid_actions'] else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uri', '-u', default='ws://localhost:8765/ws')
    parser.add_argument('--model', type=Path, default=DEFAULT_MODEL)
    parser.add_argument(
        '--seed', '-s', type=int, help='Accepted for launcher compatibility; inference is deterministic'
    )
    args = parser.parse_args()
    if not args.model.is_file():
        parser.error(f'Model not found: {args.model}. Train one with python -m ppo.train.')
    asyncio.run(PPOAgent(args.uri, args.model).run())


if __name__ == '__main__':
    main()
