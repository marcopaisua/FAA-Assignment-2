# Tuning and evaluation

These scripts test agents using either the professor's game logic or the separate
hard variant. They run games faster than real time without starting the server or opening the browser. The
results help us develop the agents; the final comparison and full-game checks
on the professor's server are still to be done.

## How the fast runner relates to the servers

- The professor's live server and the custom server's standard mode use the
  professor's game rules. The custom server subclasses the professor's server and adds a different viewer, browser controls, automatic
  agent launching, pause and resume, optional start wave and wave cap, history,
  and visual overlays. These make the game easier to play and inspect.
- Neither live server is sped up by default: both run at 30 simulation ticks per
  second in real time. The custom viewer's visual effects do not change game rules.
- The tuning and evaluation scripts do **not** start either server. Standard
  mode uses `SpaceInvaders` from `professor_interface/server/logic.py`; hard mode
  uses `HardSpaceInvaders` from `hard_game/logic.py`. They apply
  actions and advance each tick by 1/30 simulated second without waiting 1/30 real
  second, so wall-clock execution is faster. This is a runner or adapter, not a
  separate real-time server.
- Standard mode keeps the professor's game logic. Hard mode adds the documented
  progression and continuous formation phase; it retains the other game rules.
  Seed selection, action timing, training rewards and stopping limits are added by
  our runner. PPO's reward is a training signal and does not change the game score.
- A fast-run result is not proof of the same result over a live WebSocket: agent
  and server scheduling can change when actions arrive. `tests/compare_servers.py`
  compares the two live servers in standard mode; it does not compare the fast
  runner with a live server or run hard mode on the professor's server. Check
  selected fast and live runs separately and report any differences.

## Run the scripts

From the repository root, activate the virtual environment and run:

```bash
# Weighted centroid: tune and evaluate the selected configuration
caffeinate -i python tuning_evaluation/centroid_tuning_evaluation.py --workers 4

# Simple centroid: tune and evaluate the selected configuration
caffeinate -i python tuning_evaluation/simple_centroid_tuning_evaluation.py --workers 4

# Supplied random agent: evaluate only
caffeinate -i python tuning_evaluation/random_evaluation.py --workers 4
```

`caffeinate -i` prevents idle system sleep on macOS while a command runs; omit it
on other systems. These three scripted-agent commands run several games at once
using worker processes and show progress. PPO's workflow below runs candidates
and evaluation games sequentially.

All four evaluation scripts write a new JSON file in
`tuning_evaluation/results/` **after completion** and accept `--output path.json`
and `--smoke`. They do not overwrite existing results; smoke checks are not
evaluations. Interrupted runs do not automatically resume. Git ignores evaluation
results, while trained models in `models/` can be committed for the report and
submission. Scripted
results record source hashes; PPO results record model hashes, settings when
available and library versions. Record the code revision for every experiment.

## Select the difficulty

All training and evaluation commands default to `--difficulty standard`. Add
`--difficulty hard` to any of the four evaluation scripts, or to
`python -m ppo.train`, to use the hard variant. For example:

```bash
python tuning_evaluation/centroid_tuning_evaluation.py --difficulty hard --workers 4
python tuning_evaluation/ppo_tuning_evaluation.py --model models/ppo.zip --difficulty hard
python -m ppo.train --output models/ppo-hard.zip --difficulty hard
```

Results and new PPO training settings record the selected difficulty. Evaluating
a standard-trained model on hard mode does not retrain it; use the last command
to train separately on hard mode. Use the same game seeds and limits when
comparing modes, and report that hard mode also fixes formation-motion jumps.
See the [complete progression rules](../README.md#hard-mode).

## Shared protocol and seed policy

A seed is a number that controls the game's randomness. Different seeds give us
different games. Use the same game seeds when comparing agents. If an agent also
uses randomness, record its seed too.

`common.py` defines three separate seed groups:

| Group | Game seeds | Purpose |
|---|---|---|
| **Training** | 0–999 | Games sampled while training PPO |
| **Development** | 1000–1999 | Tune settings and make decisions; never use as the final test |
| **Final evaluation** | 2000–2999 | Reserved for final comparison after decisions are fixed |

The scripted centroid tuning scripts use 1000–1029 for the first search,
1100–1129 for refinement and 1500–1599 to check the selected settings. PPO uses
1000–1029 for candidate screening and 1500–1599 to check the selected model; it
has no refinement stage. All are development seeds.
We plan to compare the finished agents on 2000–2099 for the final report.
The development check uses different games from candidate selection. We can
make changes based on that check; the final set is for reporting finished agents.

The random agent has its own random-number generator. For each game, the script
uses the same seed number for the game and the agent and records both. They are
separate generators; using the same number does not prove their random streams
are independent. PPO records its training seed separately; deterministic
evaluation adds no action-sampling seed.

Scripted-agent scripts stop after the development check; a scripted-agent final
evaluation still needs to be added. PPO supports an explicit `--final` evaluation
of a fixed model on 2000–2099. If final results lead us to change an agent, use
a fresh final set to assess the revised agent. Seed 42 in
play commands is just an example. The professor's original tests use their own
seeds and are not part of the evaluation.

All evaluations start at wave 1 and use the selected game logic. The random
and centroid agents can act once per tick. PPO chooses once every three ticks,
issuing at most one action on the first tick. Every tick still advances 1/30
simulated second. This decision-frequency difference is part of the agents and
should be reported when comparing them. Evaluations stop on defeat, after 200
waves cleared or at 200,000 ticks. PPO training has a separate 50-wave cap.
`common.py` runs the simple and random agents; the weighted agent has its own
runner, and PPO uses a Gymnasium adapter.

For each evaluation game, the results include its seed, ending, score, waves
cleared, lives lost, ticks, moves and shots. The summaries include averages, sample
standard deviations, ranges and counts, plus the settings and environment used.

The same seed starts the game with the same random state, but different actions
can lead to different events. The server and agent also run independently, so
real-time connection timing may change results. Repeat selected games through
the professor's server and report any differences from these fast runs.

## Selected configuration files

After a complete centroid tuning run, the selected settings are written to `configurations/centroid_standard.json`,
`configurations/centroid_hard.json`, `configurations/simple_centroid_standard.json`
or `configurations/simple_centroid_hard.json`, depending on the agent and mode.
The full run remains in `tuning_evaluation/results/`. Selected configuration files
can be committed; the detailed results are Git-ignored.

Smoke runs never save selected configurations. Files are not overwritten on a
repeat run: provide both `--output` and `--configuration-output` paths as needed.
The custom interface automatically loads the selected settings matching its
difficulty. A separately launched agent loads standard settings by default; pass
`--difficulty hard` for the hard-mode server. CLI parameter options can override
those settings; use `--equal-weight` to override the weighted centroid's offset.

## Agent parameters and what we tune

| Agent | Behaviour or training parameters | Tuned here and why |
|---|---|---|
| Random | No behaviour settings; its separate random generator uses the game seed | Nothing: it is the unchanged baseline |
| Simple centroid | Selected shooting distance 1.9 cells; movement tolerance 0.8 cells in both modes | Both: test when to shoot and how close to follow the mean |
| Weighted centroid | Standard: 1.9 / 0.4 / 1; hard: 2.2 / 0.2 / 4 (distance / tolerance / offset); exponent fixed at 1 | Distance, tolerance and offset/equal weighting: test interception, positioning and relative influence of low aliens |
| PPO | Network, rewards, decision interval and training settings below | Initially gamma and learning rate only: test the value of future rewards and update size using three configurations |

PPO's reward, input features, two 64-neuron layers, three-tick decision interval
and remaining training settings are fixed in the current tuning script. The
initial candidate list is `PPO_CONFIGURATIONS` in `ppo_tuning_evaluation.py`;
it can be edited. The PPO `--training-seed` changes the random training run,
but one tuning invocation uses only one such seed for all candidates. Repeat
with other training seeds to assess variation.

## Weighted centroid

The agent holds during dives, shoots nearby divers and otherwise follows the
height-weighted alien centroid. Selected standard settings are shooting distance 1.9,
tolerance 0.4 and weight offset 1; hard settings are 2.2, 0.2 and 4. See the [design record](../docs/agent-design.md).

1. Test 96 combinations: shooting distance 1.2–2.6 in steps of 0.2; movement
   tolerance 0.3, 0.5 or 0.7; weight offset 1, 2 or 4, or equal weights. The
   current 1.9 distance is not separately included in this initial grid.
2. Refine the five best: test distance and tolerance at each selected value and
   ±0.1 while retaining its weight choice. Remove invalid and duplicate combinations.
3. Evaluate only the best refined configuration on the development-check seeds.

Rank configurations by: (1) the highest percentage reaching the cap and (2) the
fewest lives lost on average. When none of a configuration's runs reach the cap,
use the highest mean waves and then score to distinguish otherwise tied results.
For cap-reaching configurations, the next measure is the fewest mean ticks among
capped games. Break remaining ties by lower distance, tolerance and weight offset,
in that order; equal weighting comes before numeric offsets. This makes the hard
mode search informative even when every game ends before the cap.

The selected values are **1.9 / 0.4 / 1** for standard and **2.2 / 0.2 / 4**
for hard mode. A new search uses the parameter grid and seed policy above.

## Simple centroid

This baseline tracks the unweighted centroid, moves even during dives, shoots
when no alien dives and shoots only nearby divers during attacks. Shooting has
priority over movement. Its selected settings in both modes are distance 1.9 and tolerance 0.8.

1. Test 24 combinations: shooting distance 1.2–2.6 in steps of 0.2 and tolerance
   0.3, 0.5 or 0.7.
2. Refine the top five with distance and tolerance offsets of -0.1, 0 and +0.1;
   remove invalid and duplicate combinations.
3. Evaluate only the best refined configuration on the development-check seeds.

Rank configurations by: (1) the highest percentage reaching the cap, (2) the
most waves cleared on average, (3) the fewest lives lost on average, (4) the
highest average score, then (5) the fewest ticks on average among games that
reached the cap. Break remaining ties by lower distance, then lower tolerance.
Waves and score help distinguish agents that lose before reaching the cap.

The script saves its selected configuration; the custom interface loads the
matching file at launch. Separate launches default to standard and support
`--difficulty hard`, `--shoot-distance` and `--centroid-tolerance`.

## Random baseline

The supplied random agent has **no behaviour parameters to tune**. The script
calls its original `DummyAgent.deliberate` method. For each game, the agent's
NumPy random generator is seeded with the game seed; both seeds are recorded.

Run the script to generate development-check evidence. Use the reserved final
seeds only after the agents and evaluation protocol have been fixed.

## PPO

Install the optional dependency with `python -m pip install -e '.[ppo]'`.

- `python -m ppo.train --output models/my-ppo.zip` trains a new model and
  saves its settings alongside it. Output files are never intentionally overwritten.
- `python tuning_evaluation/ppo_tuning_evaluation.py --model models/my-ppo.zip`
  evaluates a fixed model on development-check seeds 1500–1599.
- Add `--tune` to train three initial configurations, compare them on seeds
  1000–1029, and evaluate the selected model on 1500–1599. Candidate models are
  saved in a new folder under `models/` and can be committed. Training seed 11
  is the default;
  use `--training-seed` to repeat with another seed and `--steps` to change the
  decision budget. Candidates are trained and evaluated sequentially.
- The current candidates are `(gamma, learning rate)` = `(0.995, 0.0003)`,
  `(0.990, 0.0003)` and `(0.995, 0.0001)`. These are three explicit combinations,
  not a full grid. Each is trained once with the same training seed. Select by
  highest cap rate, then most average waves, fewest average lives lost, highest
  average score and fewest average ticks among capped games; exact ties retain
  candidate order. The development check does not select another candidate.
- Add `--final` to evaluate a **fixed** model on seeds 2000–2099 after decisions
  are complete. Never use final results to choose or tune a model.
- `--smoke` runs a tiny workflow check, not an evaluation. Results are saved as
  JSON under `tuning_evaluation/results/` by default, including each game and its
  ending. Evaluation uses the standard 200-wave and 200,000-tick limits.

PPO training samples game seeds 0–999, and each game ends on defeat, at 50 waves
cleared, or at 200,000 ticks. It observes 22 features and selects idle, left, right
or shoot once every three ticks. Rewards are +1 per positive 10-point score increase,
+1 per wave cleared, -15 per life lost and -0.001 per tick. The score increase includes
the game's wave bonus; negative score changes are not directly penalised. These are
training rewards, not the reported game score. The initial settings are:
600,000 decisions, learning rate 0.0003, discount factor 0.995, entropy 0.01,
1024-decision rollouts, batch size 128, five epochs and two 64-neuron layers.
Stable-Baselines3 completes whole rollouts, so the actual number of decisions can
slightly exceed the requested budget. The PPO policy and value networks each have
two hidden layers of 64 neurons. Other PPO settings use library defaults. The
model is evaluated deterministically. See the [PPO design record](../docs/agent-design.md#ppo-agent)
for its 22 inputs and action rules. Live network scheduling can differ from the
fast runner; compare a few runs on both servers before drawing conclusions.
