"""Integrity and deterministic action-replay checks against the frozen template."""
import hashlib
import json
from pathlib import Path
import random
import unittest
from professor.server.server import SpaceInvadersGameServer
from custom.server import BrowserGameServer


class TestReferenceIntegrity(unittest.TestCase):
    def test_original_game_server_agents_and_configuration_are_unchanged(self):
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads((root / 'tests/reference_manifest.json').read_text())
        for name, expected in manifest['sha256'].items():
            with self.subTest(file=name):
                self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), expected)


class TestReferenceEquivalence(unittest.IsolatedAsyncioTestCase):
    async def test_fixed_action_traces_have_identical_states_observations_and_rng(self):
        for seed in (0, 1, 42, 137083):
            with self.subTest(seed=seed):
                reference = SpaceInvadersGameServer(seed=seed)
                browser = BrowserGameServer(seed=seed)
                await reference.on_player_connect(1)
                await browser.on_player_connect(1)
                await browser.on_handshake(1, {'name': 'Browser keyboard'})
                actions = random.Random(seed)
                choices = [None, {'action': 'move', 'direction': 'WEST'},
                           {'action': 'move', 'direction': 'EAST'}, {'action': 'shoot'}]
                for frame in range(1200):
                    action = choices[actions.randrange(len(choices))]
                    if action:
                        await reference.process_action(1, action)
                        await browser.process_action(1, action)
                    await reference.tick(1 / 30)
                    await browser.tick(1 / 30)
                    # Polling the viewer must not consume RNG or mutate physics.
                    browser.get_state()
                    self.assertEqual(browser.game.get_state(), reference.game.get_state(), (seed, frame))
                    self.assertEqual(browser.game.rng.bit_generator.state, reference.game.rng.bit_generator.state)
                    if reference.game.game_over:
                        # Browser-only owner release happens after the run ends.
                        break
                    self.assertEqual(browser.get_agent_state(1), reference.get_agent_state(1), (seed, frame))
                await browser.shutdown()
