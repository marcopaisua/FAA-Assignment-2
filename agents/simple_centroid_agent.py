"""Simple baseline: track the mean alien x and shoot nearby divers."""
import argparse
import asyncio
import math
from typing import Any, Mapping

from agents.base_agent import BaseAgent
from agents.centroid_agent import DEFAULT_SHOOT_DISTANCE


def unweighted_centroid(aliens: list[Mapping[str, Any]]) -> float | None:
    active = [alien for alien in aliens if alien.get('active', True)]
    return math.fsum(alien['x'] for alien in active) / len(active) if active else None


def choose_action(state: Mapping[str, Any] | None) -> dict[str, str] | None:
    if not state or state.get('game_over'):
        return None
    aliens = [alien for alien in state.get('aliens', []) if alien.get('active', True)]
    if not aliens:
        return None
    actions = state.get('valid_actions', [])
    shoot = {'action': 'shoot'}
    divers = [alien for alien in aliens if alien.get('is_diving', False)]
    player_y = state.get('player_y', 0.0)
    close_diver = any(math.hypot(alien['x'] - state['player_x'], alien['y'] - player_y)
                      <= DEFAULT_SHOOT_DISTANCE for alien in divers)
    if shoot in actions and (not divers or close_diver):
        return shoot
    target = unweighted_centroid(aliens)
    assert target is not None
    delta = target - state['player_x']
    # The ship moves in whole cells; a half-cell deadband avoids oscillation.
    if abs(delta) <= 0.5:
        return None
    move = {'action': 'move', 'direction': 'EAST' if delta > 0 else 'WEST'}
    return move if move in actions else None


class SimpleCentroidAgent(BaseAgent):
    async def deliberate(self) -> dict[str, str] | None:
        return choose_action(self.current_state)


def main() -> None:
    parser = argparse.ArgumentParser(description='Follow the unweighted centroid and shoot nearby attackers')
    parser.add_argument('--uri', '-u', default='ws://localhost:8765/ws', help='Game WebSocket URI')
    parser.add_argument('--seed', '-s', type=int, default=None,
                        help='Accepted for launcher compatibility; this policy uses no randomness')
    args = parser.parse_args()
    asyncio.run(SimpleCentroidAgent(server_uri=args.uri).run())


if __name__ == '__main__':
    main()
