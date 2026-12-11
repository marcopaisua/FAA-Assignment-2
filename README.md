# FAA Practical Assignment 2 — Space Invaders

Universidade de Aveiro · Fundamentos de Aprendizagem Automática · 2026/2027

Build and evaluate an agent for the professor's Space Invaders game.
The first scripted agent tracks the wave centroid and shoots nearby divers.
A formal evaluation and baseline comparison remain to be completed.

## Repository structure

```text
.
├── Assignment Brief.pdf
├── agents/               # One shared copy of all agent code
├── configurations/       # Selected scripted-agent settings per difficulty
├── ppo/                  # PPO inputs, training environment and script
├── models/               # Trained models and their settings
├── hard_game/            # Optional harder progression and smooth formation motion
├── tests/                # Project and server compatibility tests
├── professor_interface/  # Reference server, original viewer and tests
├── custom_interface/     # Custom server and browser UI
├── docs/                 # Agent design and decisions
├── tuning_evaluation/    # Evaluation scripts, guide and local results
├── pyproject.toml        # Shared project installation
├── .gitignore
└── .editorconfig
```

The reference comes from [detiuaveiro/ai-space-invader-template](https://github.com/detiuaveiro/ai-space-invader-template),
commit `a3cf53e6f90e857213c857cd2434b7a84a0445c7`. Unused documentation-publishing
workflow and original ignore rules remain omitted; shared root ignore rules apply.

## Setup

Requires Python 3.10 or newer. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Install from the repository root. Dependencies are declared in the root
`pyproject.toml`; record the environment used for final experiments.

## Choose a version

Run these commands from the repository root, with the virtual environment active.
Run one version at a time: both use <http://localhost:8765/> by default.
Stop the current server with Ctrl+C before switching and refresh the browser.

### Custom version

```bash
python -m custom_interface.server --host 127.0.0.1 --seed 42
```

To use the separate hard mode, start the custom server with:

```bash
python -m custom_interface.server --host 127.0.0.1 --seed 42 --difficulty hard
```

The page label and session history identify the selected difficulty. The default
is `standard`; difficulty is selected when the server starts. See
[Hard mode](#hard-mode) for its rules.

On macOS, the custom server prevents idle system sleep while it runs; the screen
can still lock or turn off. Stopping the server releases that request. Closing a
laptop lid or manually putting the Mac to sleep can still suspend the game.

The browser title includes Custom, and the page has a CUSTOM label.
Select **Manual** or an automatic agent, then press **Play**.

- Manual: A/D or left/right arrows to move, Space to shoot. Hold a key to repeat.
- Automatic: launches the shared agent's normal Python entry point in a separate
  process over the standard WebSocket connection. With a server seed, that same
  seed is passed to the agent.
- Wave cap: off means unlimited. Enable it and enter how many waves to clear.
  The input initially shows 100; enter **200** to match the evaluation cap.
  Reaching it ends the run and preserves its results.
- Starting wave: off means wave 1. Enable it and enter a value from 1–99.
  Reset returns to that wave. Score and checkpoint start at zero, so this shortcut
  does not reproduce the difficulty state of naturally reaching the same wave.
- Pause game / Resume game: freeze and continue the current board and run. The
  selector stays locked; only Resume and Reset are enabled while paused.
- Reset: record the run in session history and restore the initial board.

The missile tip shows the projectile's position. The ship and alien rings each
have a radius of 0.4 cells; their overlap shows the 0.8-cell collision distance.
Only diving aliens can hit the ship. A laser hits an alien when the missile tip
is within 0.8 cells of its centre; the alien ring alone does not show that distance.
Use **Show agent overlay** to inspect either centroid agent’s target, movement
tolerance and shooting-distance circle during a custom-launched run. Manual and
Random modes show their controls or decision rule and available-action count;
they have no centroid target or shooting threshold. The overlay is a visual aid,
disabled by default, and reflects the selected parameters used by the running agent.

History is stored in this browser tab’s session storage, so it survives reloads
and server restarts in the same tab. Closing the tab normally ends the session.
If browser storage is unavailable or full, new history stays in memory only.
Fonts are served locally; their licence is in `custom_interface/viewer/source-sans-3-license.txt`.
Register new automatic choices in `AUTOMATIC_AGENTS` in `custom_interface/server.py`.
Every agent implementation belongs in the shared `agents/` folder.

### Professor version

```bash
python -m professor_interface.server.server --host 127.0.0.1 --seed 42
```

This serves the professor's original UI, including its original Start/Reset
buttons. The browser is a viewer; connect an agent separately in another terminal:

```bash
source .venv/bin/activate
python -m agents.dummy_agent --seed 42
```

The same shared agent can connect to either server. For the supplied terminal
keyboard controls, use `python -m agents.manual_agent` instead.
If targeting a non-default server address, use the agent's `--uri` option where
supported, for example `python -m agents.dummy_agent --uri ws://localhost:8765/ws`.

## Simple scripted baseline

Select **Simple centroid agent** in the custom UI, or connect it to either server:

```bash
python -m agents.simple_centroid_agent --uri ws://localhost:8765/ws
```

The agent follows the unweighted mean horizontal position of active aliens,
including during dives. When no alien is diving, it shoots whenever shooting is
legal. During an attack it shoots only when a diver is within the weighted
selected shooting distance (currently 1.9 cells); otherwise it continues
to track the centroid. Its selected movement tolerance is currently 0.8 cells
in both difficulty modes.
Shooting takes priority over movement because the server accepts one action at a
time. The deterministic policy accepts `--seed` for launcher compatibility and
has not yet been formally evaluated.

The [baseline evaluation guide](tuning_evaluation/tuning_evaluation.md) covers tuning this agent
and evaluating the supplied random agent on the shared development-check seeds.

## Centroid and proximity agent

The [design record](docs/agent-design.md) covers the policy and its current
selected parameters. Final evaluation is still required.

Select **Centroid agent** in the custom UI and press Play, or run the same shared
agent against either server from the repository root:

```bash
python -m agents.centroid_agent --uri ws://localhost:8765/ws
```

The action priorities are:

1. **Any active attacker:** hold position. Shoot only if a diving alien is within
   the selected shooting distance and shooting is available; otherwise idle. This also applies
   while an attacker is still far away or the gun is cooling down. Proximity is
   straight-line distance; horizontal alignment is deliberately not checked.
2. **No attacker:** move towards the height-weighted horizontal centroid of all
   active aliens. Each weight is `1 / (height above player + offset)`; the offset
   prevents extreme weights near the ship. Idle within the selected tolerance of
   that centroid, or if movement is unavailable. The agent does not shoot freely.

The policy has no dodging, prediction or random action selection. The selected
settings are loaded from `configurations/` automatically. They can be overridden:

```bash
python -m agents.centroid_agent --shoot-distance 2 --centroid-tolerance 0.5
```

The agent accepts `--seed` for launcher compatibility but does not use randomness;
the server seed still controls the game. The custom selector loads the configuration
matching its server difficulty. A separately launched agent defaults to standard;
pass `--difficulty hard` when connecting to the hard-mode custom server. Missing
or invalid selected configurations are reported rather than silently ignored.

The [tuning and evaluation guide](tuning_evaluation/tuning_evaluation.md) defines
shared training, development and final seed ranges and explains each search.

## PPO agent

PPO learns a policy from game rewards. Install its optional dependencies with
`python -m pip install -e '.[ppo]'`. They are not required for the scripted agents.

- Train a new model: `python -m ppo.train --output models/my-ppo.zip`
- Run a model against either server: `python -m agents.ppo_agent --model models/my-ppo.zip`
- The custom interface uses `models/ppo.zip` for its **PPO agent** option.
  To use another model there, train it to that path when it does not already exist.
- Trained models and their settings are stored in `models/` and can be committed.
  `models/ppo.zip` is an initial model trained on the standard game; it is not
  yet a final tuned model. See [model details](models/README.md).
- Evaluate: `python tuning_evaluation/ppo_tuning_evaluation.py --model models/ppo.zip`
- Tune three initial configurations: `python tuning_evaluation/ppo_tuning_evaluation.py --tune`

See the [tuning and evaluation guide](tuning_evaluation/tuning_evaluation.md) for seed
ranges, rewards, options and interpretation. The live agent acts once per three
received state messages; real-time network scheduling can differ from the fast runner.


## Game difficulty and wave progression

**Standard simulation rate: 30 FPS**, the professor server’s default. Use this
rate for development and all agent comparisons. The simulation step is 1/30
second; the browser display refresh rate may differ.

The professor's rules in `professor_interface/server/logic.py` determine difficulty from
wave **W** and current score **S**. Newly spawned diving aliens use:

```text
dive speed      = min(14, 8 + 0.01*S + 0.5*(W - 1))
dive interval   = max(1, 3 - 0.005*S - 0.2*(W - 1)) seconds
max divers      = min(3, 1 + floor((W - 1)/2))
formation       = 10 aliens in waves 1–2; 15 from wave 3 onwards
```

The dive speed is fixed when an alien starts its dive. The current difficulty
scale also controls formation movement. An alien hit by a laser is worth 10
points; clearing a wave adds 100 and sets a score checkpoint. A diver reaching
the bottom costs 10 points, without taking the score below the checkpoint; a
collision with the player costs a life and returns the score to the checkpoint.

| Setting | Limit | When it is reached |
|---|---:|---|
| Formation size | 15 aliens | Wave 3 onward |
| Simultaneous divers allowed | 3 | Wave 5 onward |
| Dive interval | 1 second minimum | When `0.005*S + 0.2*(W - 1) >= 2` |
| Dive speed | 14 units/second maximum | When `0.01*S + 0.5*(W - 1) >= 6` |

In a normal run starting at wave 1, all configured difficulty limits have been
reached by **wave 5**: each cleared wave increases the checkpoint by at least the
100-point wave bonus, so the score on entering wave 5 is at least 400. With no
miss penalties, the interval can reach its minimum during wave 3 and speed its
maximum during wave 4. Penalties and score changes mean those earlier milestones
are not unconditional. Once the caps are reached, the corresponding settings do
not continue increasing; individual enemy movements and dive choices still vary.

The maximum diver count is a limit, not proof that several aliens actually dive
at once. A dive may finish before the next one starts; overlap has not been verified.

The starting-wave shortcut sets the wave but starts the score and checkpoint at
zero. For example, starting at wave 5 is not the same as reaching it normally:
some difficulty settings also depend on score. Starting with zero score, the
interval reaches its minimum by wave 11 and speed its maximum by wave 13. Use
this shortcut for testing, not as a substitute for a normal evaluation run.

## Hard mode

Hard mode is a separate, optional game variant. The professor's server and
standard game remain unchanged. Let `W` be the wave, `S` the current score and
`extra = max(0, W - 5)`. First calculate the professor's values:

```text
base_speed    = min(14, 8 + 0.01*S + 0.5*(W - 1))
base_interval = max(1, 3 - 0.005*S - 0.2*(W - 1)) seconds
base_divers   = min(3, 1 + floor((W - 1)/2))
```

Hard mode uses:

```text
dive_speed    = min(18, base_speed + 0.25*extra)
dive_interval = max(0.3, base_interval - 0.05*extra) seconds
max_divers    = min(5, base_divers + floor(extra/5))
```

Formation size, player lives, actions, shooting, collision rules, scoring and
the 30 FPS default are unchanged. The three progression values match the
standard rules through wave 5. From wave 6, speed and attack frequency increase;
the allowed diver count increases at waves 10 and 15. The diver count is a
maximum, not a guarantee of that many simultaneous attacks.

| Wave | Dive speed | Dive interval | Divers allowed |
|---:|---:|---:|---:|
| 5 | 14 | 1.00 s | 3 |
| 10 | 15.25 | 0.75 s | 4 |
| 15 | 16.50 | 0.50 s | 5 |
| 19 | 17.50 | 0.30 s | 5 |
| 21 onward | 18 | 0.30 s | 5 |

This table assumes a normal run from wave 1, where the base speed and interval
caps are reached by wave 5. A start-wave shortcut with score zero can produce
different values because the base formulas also depend on score.

Hard mode also fixes the formation jump when score changes its speed. It
accumulates movement phase over time instead of applying the new speed to all
past elapsed time. This changes actual alien trajectories, not just rendering,
and applies from wave 1. Therefore hard mode is not trajectory-identical to
the standard game even during waves 1–5. Existing diving aliens keep the speed
assigned when their dive started, as in the original.

The custom server selects the variant with `--difficulty hard`; the fast
training and evaluation scripts accept the same flag. Both default to standard.
The professor's original live server runs standard only. Include the movement
fix as well as the harder progression when interpreting a standard-versus-hard
comparison. Full comparative evaluations are still to be run.

## Why the versions behave differently

The professor server and the custom server's default standard mode use the same
professor game rules, collisions, scoring, cooldowns, difficulty and default
simulation timing. The optional hard mode changes progression and formation motion
as described above. `custom_interface/server.py` subclasses the reference server
and serves its own viewer. Standard mode uses the original game object; hard mode
substitutes the separate hard-mode game object.
Agents receive the original observation schema in either version.

We created the custom server to make playing, testing and observing agents easier.
It does not speed up the game: both live servers normally advance in real time at
30 ticks per second. The separate tuning runner advances those same-sized ticks as
fast as the computer allows, using whichever difficulty was selected.

The differences between the live versions are the controls around the game. The
professor version expects separate Python agents and uses its original connection/reset/game-over behaviour.
The custom version additionally launches agents, accepts browser keyboard input,
keeps finished scores visible, releases completed player connections, manages
pause/resume and keeps page-session history. These convenience lifecycle changes
apply only to the custom server. Its automatic agent runs through the same shared
Python module and WebSocket protocol as a separately launched agent.

## Evaluation and checks

The agreed testing cap is **200 waves cleared**: for a run starting in
wave 1, stop as wave 201 begins. Report score, waves cleared and lives lost for
each run and label whether it reached the cap, ended by game over or hit the tick
limit. A game stopped at the cap is not a defeat; report cap hits alongside the
summary metrics. Manual runs remain unlimited by default.

The custom UI cap is an interactive convenience. The live comparison script
observes each real server and stops its run after the requested number of waves; it does not change the professor's server.

The tuning and evaluation scripts use the selected game logic directly, without
either server or a browser, so games run as fast as the computer allows. Use the same
seeds, game rules and stopping limits when comparing agents. Scripted agents decide
every tick; PPO decides every three ticks. Repeat selected games through the real-time
servers: network scheduling can change outcomes even with the same seed.

### Project tests and server comparison

From the repository root, with the virtual environment active:

```bash
# Agent, server and controlled-timing compatibility tests
python -m unittest discover -s tests -v

# Browser control tests
node --test tests/browser_controls.test.cjs

# Compare the same agent on both real-time servers
python tests/compare_servers.py --agent centroid --seeds 1000 --waves 1
```

The controlled compatibility tests run the random and two centroid agents through
both server classes with the same seed and one action per tick. They compare decisions, observations,
full game state and final results until defeat or 200 cleared waves. They also
check the professor's reference file hashes, collision rules, action limits,
cooldowns, scoring, waves, timing and random-number generator state. These tests
control the timing, so they do not prove that independent real-time runs match.

`tests/compare_servers.py` starts both real servers and separate agent processes.
For each seed, it compares score, waves cleared, lives lost and ending after the
specified number of waves or game over. It reports differences and exits with
code 1 if results differ. Use `--agent random`, `--agent simple_centroid` or `--agent ppo` for
other agents, and `--output path.json` to save a new result file. The centroid
parameters can be set with `--shoot-distance`, `--centroid-tolerance` and, for
the weighted agent, `--weight-offset` or `--equal-weight`.

These comparisons run in real time: one wave can take tens of seconds, and 200
waves can take roughly an hour. For a longer comparison, set `--waves 200` and
increase `--timeout` (seconds). Matching results in a small check do not prove
that all seeds or independently scheduled runs will match.

The professor's original tests remain in `professor_interface/tests/` and can be run with:

```bash
cd professor_interface
python -m unittest discover -s tests -v
```

## Group identification

| Student number | Name | E-mail |
|---|---|---|
| 137083 | Marco Pais | To fill in |
| To fill in | To fill in | To fill in |
| To fill in | To fill in | To fill in |

- Group number: to fill in.
- Topic: Space Invaders agent.
- Topic e-mail to the professor: status to confirm.

## Remaining work

Both centroid agents have been tuned on standard and hard difficulty. A final
baseline comparison and full-game professor-server reproducibility check remain.

- **Train and tune PPO:** compare the initial configurations and independent
  training seeds, then select and record a model. Keep the random and simple
  scripted agents as baselines.
- **Complete a fair comparison:** evaluate all selected agents, including the
  random and simple scripted baselines, under the same game, 30 FPS, starting
  wave, seeds and stopping rules. Reserve game seeds 2000–2099 for the final
  comparison after agent and protocol decisions, and record the random agent's
  own seed. Verify the final seeds have not influenced model or protocol choices.
  Report score, waves cleared, lives lost, mean and spread, capped runs and failures.
  The 200-wave cap and 200,000-tick limit are evaluation choices, not natural
  game-over results. See [baseline results](tuning_evaluation/tuning_evaluation.md).
- **Verify live-server reproducibility:** use the comparison script to stop at
  the cap without modifying the professor server. Repeat selected seeded games
  through the real WebSocket connection, compare the outcomes and document any
  differences from the fast direct-logic runner. A short connection check passed;
  full-game matching has not been established.
- **Keep the results:** files under `tuning_evaluation/results/` are local and
  Git-ignored. Decide which files to include in the submission. Record the code
  version, dependencies, commands, seeds and parameters used.
- **Finish the README/report:** complete group identification and topic-email
  status; explain the problem, observations, approach, optimisation, search space,
  protocol and separation of tuning and evaluation seeds. Add the final comparison
  table with spread, failure analysis, limitations, conclusions and next steps.
- **Prepare required figures and issues:** include an agent or pipeline diagram,
  a game-behaviour plot, a baseline comparison with spread, and a learning curve
  or diagnostic plot. Caption and discuss each. Document any genuine template
  issues with steps to reproduce them.

For report figures, use Source Sans 3 and the group's agreed colour palette.
Check `Assignment Brief.pdf` before submission; these items do not by themselves
establish that every deliverable is complete.

## Viewer typography

The viewer defines five shared font-size tokens in `styles.css`:

| Token | Size |
|---|---|
| XS | 12 px / 0.75rem |
| SM | 14 px / 0.875rem |
| MD | 16 px / 1rem |
| LG | 18 px / 1.125rem |
| XL | 22 px / 1.375rem |

Metric values use LG; button labels and metric titles use XS.
