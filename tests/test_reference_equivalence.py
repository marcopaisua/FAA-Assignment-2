"""Integrity and deterministic action-replay checks against the frozen template."""
import hashlib
import json
from pathlib import Path
import random
import unittest
from professor.server.server import SpaceInvadersGameServer
from professor.server.logic import Laser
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


class TestRulesAndControls(unittest.IsolatedAsyncioTestCase):
    async def pair(self, fps=30):
        reference = SpaceInvadersGameServer(seed=42, fps=fps)
        custom = BrowserGameServer(seed=42, fps=fps)
        await reference.on_player_connect(1)
        await custom.on_player_connect(1)
        return reference, custom

    def assert_full_state_equal(self, reference, custom):
        def snapshot(game):
            return {
                **{k: v for k, v in vars(game).items() if k not in {'aliens', 'lasers', 'rng'}},
                'aliens': [vars(a).copy() for a in game.aliens],
                'lasers': [vars(laser).copy() for laser in game.lasers],
                'rng': game.rng.bit_generator.state,
            }
        before = snapshot(custom.game)
        custom.get_state()
        self.assertEqual(snapshot(custom.game), before, 'Viewer polling changed the game')
        self.assertEqual(snapshot(reference.game), snapshot(custom.game))
        if not reference.game.game_over:
            self.assertEqual(reference.get_agent_state(1), custom.get_agent_state(1))

    async def test_action_bounds_invalid_commands_and_shoot_cooldown(self):
        reference, custom = await self.pair()
        for direction, expected in [('WEST', 0), ('EAST', 10)]:
            for _ in range(25):
                for server in (reference, custom):
                    await server.process_action(1, {'action': 'move', 'direction': direction})
                self.assert_full_state_equal(reference, custom)
            self.assertEqual(custom.game.player_x, expected)
        for action in ({'action': 'move', 'direction': 'NORTH'}, {'action': 'move', 'direction': 1},
                       {'action': 'unknown'}, {}):
            for server in (reference, custom):
                await server.process_action(1, action)
            self.assert_full_state_equal(reference, custom)
        for _ in range(4):
            for server in (reference, custom):
                await server.process_action(1, {'action': 'shoot'})
            self.assert_full_state_equal(reference, custom)
        self.assertEqual(len(custom.game.lasers), 1)
        for server in (reference, custom):
            await server.tick(.6)
            await server.process_action(1, {'action': 'shoot'})
        self.assert_full_state_equal(reference, custom)
        self.assertEqual(len(custom.game.lasers), 2)
        # An action from another player cannot affect the run.
        for server in (reference, custom):
            await server.process_action(999, {'action': 'move', 'direction': 'WEST'})
        self.assert_full_state_equal(reference, custom)
        await custom.shutdown()

    async def test_tick_timing_matches_at_15_30_and_60_fps(self):
        for fps in (15, 30, 60):
            with self.subTest(fps=fps):
                reference, custom = await self.pair(fps)
                for frame in range(180):
                    action = {'action': 'shoot'} if frame % 3 == 0 else {
                        'action': 'move', 'direction': 'WEST' if frame % 2 else 'EAST'}
                    for server in (reference, custom):
                        await server.process_action(1, action)
                        await server.tick(1 / fps)
                    self.assert_full_state_equal(reference, custom)
                    if reference.game.game_over: break
                await custom.shutdown()

    async def test_wave_rewards_checkpoints_and_difficulty_match(self):
        reference, custom = await self.pair()
        for target_wave in range(2, 7):
            for server in (reference, custom):
                for alien in server.game.aliens: alien.active = False
                await server.tick(1 / 30)
            self.assert_full_state_equal(reference, custom)
            self.assertEqual(custom.game.wave, target_wave)
            self.assertEqual(custom.game.score, 100 * (target_wave - 1))
            self.assertEqual(custom.game.checkpoint_score, custom.game.score)
            self.assertEqual(custom.game.dive_speed(), reference.game.dive_speed())
            self.assertEqual(custom.game.dive_cooldown_now(), reference.game.dive_cooldown_now())
            self.assertEqual(custom.game.max_divers(), reference.game.max_divers())
        await custom.shutdown()

    async def test_laser_collision_awards_same_score_and_removes_same_entities(self):
        reference, custom = await self.pair()
        for server in (reference, custom):
            server.game.lasers = [Laser(5, 7.5)]
            for i, alien in enumerate(server.game.aliens):
                alien.active = i in (0, 2)
                alien.amp_x = alien.amp_y = 0
            server.game.aliens[2].base_x = 5
            server.game.aliens[2].base_y = 8.3
            await server.tick(.1)
        self.assert_full_state_equal(reference, custom)
        self.assertEqual(custom.game.score, 10)
        self.assertFalse(custom.game.aliens[2].active)
        await custom.shutdown()

    async def test_player_collision_and_bottom_miss_apply_same_penalties(self):
        for collision in (True, False):
            with self.subTest(player_collision=collision):
                reference, custom = await self.pair()
                for server in (reference, custom):
                    server.game.score = 50
                    server.game.checkpoint_score = 20
                    alien = server.game.aliens[0]
                    alien.start_dive(server.game.player_x, speed=5)
                    alien.x = 5 if collision else 2
                    alien.y = .5 if collision else .05
                    if not collision: alien.update(.05, 0)
                    await server.tick(.1 if collision else .01)
                self.assert_full_state_equal(reference, custom)
                self.assertEqual(custom.game.score, 20 if collision else 40)
                self.assertEqual(custom.game.lives, 2 if collision else 3)
                await custom.shutdown()
