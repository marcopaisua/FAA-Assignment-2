# FAA Practical Assignment 2 — Space Invaders

Universidade de Aveiro · Fundamentos de Aprendizagem Automática · 2026/2027

Build and evaluate an agent for the professor's Space Invaders game.
The first scripted agent tracks the wave centroid and shoots nearby divers.
A formal evaluation and baseline comparison remain to be completed.

## Repository structure

```text
.
├── Assignment Brief.pdf
├── agents/          # One shared copy of all agent code
├── professor_interface/       # Original game server, original UI and reference files
│   ├── server/      # Original game logic, server and viewer
│   ├── tests/       # Original professor tests
│   ├── assets/      # Original README logo
│   ├── README.md    # Unchanged professor instructions
│   ├── RUNNING.md   # Run instructions for our folder layout
│   ├── LICENSE
│   └── pyproject.toml  # Unchanged reference packaging file
├── custom_interface/          # Our browser controls and redesigned UI
│   ├── server.py
│   └── viewer/
├── docs/            # Centroid design and evaluation record
├── tuning_evaluation/ # Agent tuning, evaluation and local results
├── pyproject.toml   # Install both versions and the shared agents together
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

If the old layout was already installed with `pip install -e ./template`, run
`python -m pip install -e .` once in the existing environment to update the paths.
Install from the root, rather than from the reference packaging file in `professor_interface/`.
Dependencies are declared in the root `pyproject.toml`; pin the verified environment
before formal experiments.

## Choose a version

Run these commands from the repository root, with the virtual environment active.
Run one version at a time: both use <http://localhost:8765/> by default.
Stop the current server with Ctrl+C before switching and refresh the browser.

### Custom version

```bash
python -m custom_interface.server --host 127.0.0.1 --seed 42
```

On macOS, the custom server prevents idle system sleep while it runs; the screen
can still lock or turn off. Stopping the server releases that request. Closing a
laptop lid or manually putting the Mac to sleep can still suspend the game.

The browser title includes Custom, and the page has a CUSTOM label.
Select **Manual** or an automatic agent, then press **Play**.

- Manual: A/D or left/right arrows to move, Space to shoot. Hold a key to repeat.
- Automatic: launches the shared agent's normal Python entry point in a separate
  process over the standard WebSocket connection. With a server seed, that same
  seed is passed to the agent.
- Wave cap: off means unlimited. Enable it and enter how many waves to clear
  during this run (the suggested testing cap is 100). Reaching it ends the run
  and preserves its results.
- Starting wave: off means wave 1. Enable it and enter an integer from 1–99;
  Reset returns to that
  selected wave. Score and checkpoint start at zero, so this is a testing shortcut,
  not the same difficulty state as naturally reaching that wave.
- Pause game / Resume game: freeze and continue the current board and run. The
  selector stays locked; only Resume and Reset are enabled while paused.
- Reset: record the run in session history and restore the initial board.

The missile tip is drawn at the actual projectile position, with a tail towards the launch point.
Ship and alien rings each show a 0.4-cell radius: their overlap illustrates the
0.8-cell ship/alien collision threshold. Only diving aliens can hit the ship.
Laser/alien collisions use a separate 0.8-cell distance from the missile tip to
the alien centre, so the alien ring alone does not represent that hit threshold.
Use **Show agent overlay** to inspect either centroid agent’s target, movement
tolerance and shooting-distance circle during a custom-launched run. Manual and
Random modes show their controls or decision rule and available-action count;
they have no centroid target or shooting threshold. The overlay is a visual aid,
disabled by default, and uses the centroid agents' default parameters.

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
agent's default shooting distance (currently 1.9 cells); otherwise it continues
to track the centroid. It holds within 0.5 cells of the mean to avoid oscillation.
Shooting takes priority over movement because the server accepts one action at a
time. The deterministic policy accepts `--seed` for launcher compatibility and
has not yet been formally evaluated.

The [baseline evaluation guide](tuning_evaluation/tuning_evaluation.md) covers tuning this agent
and evaluating the supplied random agent on the shared held-out seeds.

## Centroid and proximity agent

For the policy, tuning results, decision history and evaluation plans, see
[Agent design and decisions](docs/agent-design.md). A separate 100-seed
headless development check reached the 100-wave cap in all runs; see that record
for lives lost, reproducibility and the distinction from real-time evaluation.

Select **Centroid agent** in the custom UI and press Play, or run the same shared
agent against either server from the repository root:

```bash
python -m agents.centroid_agent --uri ws://localhost:8765/ws
```

The action priorities are:

1. **Any active attacker:** hold position. Shoot only if a diving alien is within
   **1.9 grid cells** and shooting is available; otherwise idle. This also applies
   while an attacker is still far away or the gun is cooling down. Proximity is
   straight-line distance; horizontal alignment is deliberately not checked.
2. **No attacker:** move towards the height-weighted horizontal centroid of all
   active aliens. Each weight is `1 / (height above player + 1)`; the offset
   prevents extreme weights near the ship. Idle within **0.4 cells** of that
   centroid, or if movement is unavailable. The agent does not shoot freely.

There is no dodging, prediction, learning or random action selection. The defaults
were selected by the documented development tuning search. Parameters can be configured:

```bash
python -m agents.centroid_agent --shoot-distance 2 --centroid-tolerance 0.5
```

The tuned 0.4-cell tolerance can cause back-and-forth movement near cell
boundaries; movement was not used as a selection criterion. The agent accepts `--seed`
for launcher compatibility but does not use randomness; the server seed still
controls the game. The custom selector uses the defaults above.

The [tuning procedure](tuning_evaluation/tuning_evaluation.md) explains how to search the
centroid parameters and evaluate the selected configuration.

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

The configured diver count is an **upper bound**, not proof that dives overlap.
A diver may finish or be shot before the next dive begins; whether simultaneous
dives actually occur under current timing has not been verified.

The custom starting-wave shortcut sets the selected wave but starts score and
checkpoint at zero. Thus starting directly at wave 5 does not reproduce the
score-dependent difficulty of naturally reaching it. At zero score, the interval
is guaranteed to reach its minimum by wave 11 and speed its maximum by wave 13.
This shortcut is for debugging, not a substitute for a normal evaluation run.

## Why the versions behave differently

Both versions use the professor's game rules, collisions, rewards, cooldowns,
difficulty and simulation timing. `custom_interface/server.py` subclasses the reference
server and serves its own viewer; it does not duplicate or replace game physics.
Agents receive the original observation schema in either version.

The differences are the controls around the game. The professor version expects
separate Python agents and uses its original connection/reset/game-over behaviour.
The custom version additionally launches agents, accepts browser keyboard input,
keeps finished scores visible, releases completed player connections, manages
pause/resume and keeps page-session history. These convenience lifecycle changes
apply only to the custom server. Its automatic agent runs through the same shared
Python module and WebSocket protocol as a separately launched agent.

## Evaluation isolation and checks

The agreed testing cap is **200 waves cleared**: for a run starting in
wave 1, stop as wave 201 begins. Report score, waves cleared and lives lost for
each run and label whether it reached the cap or ended by game over. A capped
run is not a game-over result; report the number of capped runs alongside any
aggregate metrics. Manual runs remain unlimited by default.

The custom UI cap is an interactive convenience, not the formal evaluation
harness. A formal professor-server runner enforcing this cap remains to be built.


Use the professor version **without opening the browser** for formal measurements.
Keep seeds, FPS, agent transport, logging and run budgets consistent across methods.
The UI and real-time networking consume resources; interactive timing and paused
runs are not formal benchmark evidence. Independently scheduled WebSocket runs
are not guaranteed to have identical scores, even with the same seed.

Earlier fixed-seed action replays compared game states and observations between
both server classes. They do not establish end-to-end live score equivalence.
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

The weighted centroid agent has been tuned. Its direct-game development search
and held-out check reached the 200-wave cap on all 100 held-out seeds, with
some lives lost; see [the design record](docs/agent-design.md). This is not yet
a baseline comparison or a verified full-game professor-server result.

- **Develop the next agent:** build an imitation-learning agent based on the
  tuned centroid agent. Define its observations, training data and model before
  implementation; keep the supplied random and simple scripted agents as baselines.
- **Tune and evaluate the agents:** use development seeds for training and tuning,
  then evaluate all selected agents under the shared held-out protocol below.
- **Complete the report:** analyse the results and trade-offs after the agent
  evaluations are complete.
- **Complete a fair comparison:** evaluate the selected centroid agent, random
  agent and simple scripted baseline under the same game, 30 FPS, starting wave,
  seeds and stopping rules. Preliminary results on seeds 5000–5099 exist for
  all three agents; the simple-agent ranking was corrected after an initial run
  exposed those seeds. Reserve a fresh shared held-out set for the final comparison
  after agent and protocol decisions, and record the random agent's own seed.
  Report score, waves cleared, lives lost, mean and spread, capped runs and failures.
  The 200-wave cap and 200,000-tick limit are evaluation choices, not natural
  game-over results. See [baseline results](tuning_evaluation/tuning_evaluation.md).
- **Verify live-server reproducibility:** implement or agree on a way to stop at
  the cap using the unmodified professor server. Repeat selected seeded games
  through the real WebSocket connection, compare the outcomes and document any
  differences from the fast direct-logic runner. A short connection check passed;
  full-game matching has not been established.
- **Preserve results and provenance:** the tuning JSON and baseline results under
  `tuning_evaluation/results/` are local and Git-ignored. Decide which evidence to include in the
  shared submission, and record code versions, dependencies, commands, seeds and
  parameters. The centroid defaults changed after tuning, so its current source
  hash differs from the hash saved with the tuning run.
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
