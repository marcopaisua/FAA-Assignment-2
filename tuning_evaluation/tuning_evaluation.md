# Tuning and evaluation

## Weighted centroid agent

Run from the repository root after activating the project environment:

```bash
caffeinate -i python tuning_evaluation/centroid_tuning_evaluation.py --workers 4
```

This produces one new JSON file in `tuning_evaluation/results/` after all stages finish. Existing
files are not overwritten. An interrupted or failed run does not save partial
results and must be restarted. `--output path.json` chooses a new destination;
`--smoke` tests the workflow with tiny budgets and is not an evaluation.

### Procedure

The initial Cartesian grid is shooting distance 1.2 to 2.6 in steps of 0.2,
movement tolerance 0.3, 0.5 or 0.7, and height offset 1, 2 or 4 or equal
weights: 96 configurations. Each plays one game on each seed 4000–4029.
The current 1.9 default is not separately evaluated.

The five best configurations are expanded with shooting distance and tolerance
at the selected value and ±0.1; weighting is held fixed. Invalid and duplicate
configurations are removed. Each candidate plays seeds 4100–4129. The original
five configurations are included. Only the best refinement candidate is tested
on the held-out seeds 5000–5099. Held-out results do not affect selection.

Each ranking prioritises (1) highest fraction reaching 200 cleared waves,
(2) lowest mean lives lost over all games, then (3) lowest mean ticks among
capped games. If none reach the cap, the third criterion ties. Exact ties are
resolved by ascending shooting distance, tolerance and weight offset, with equal
weights before numeric offsets. Results include all games, capped and failed
counts, no-loss counts, means, sample standard deviations, minima and maxima for
score, waves, lives lost, ticks, moves and shots, and capped-game mean ticks.

Each game starts at wave 1 and stops at game over, 200 waves cleared (start of
wave 201), or 200,000 ticks; the ending is recorded. An action is applied before
one 1/30-second tick of the unmodified professor game logic. This headless
synchronous method uses neither the actual server nor WebSockets. The same seed
means the same initial randomness, not necessarily identical later events for
different policies. To assess the assignment's reproducibility requirement,
repeat selected games on the professor server with normal agent connections and
report any differences; the final baseline comparison must use the same seeds,
method and stopping rule for all agents. This script evaluates only the selected
centroid configuration in the held-out stage.

Each result contains the seed lists, parameters, source hashes and environment
metadata. Source code is not embedded. These are development and held-out
results under the stated method; report uncertainty, cap hits and failures.

## Simple centroid and random baselines

Run from the repository root with the project environment active:

```bash
caffeinate -i python tuning_evaluation/simple_centroid_tuning_evaluation.py --workers 4
caffeinate -i python tuning_evaluation/random_evaluation.py --workers 4
```

Each command writes one new JSON file in `tuning_evaluation/results/` after completion, refuses to
overwrite an existing path and shows per-stage progress. `--output path.json`
chooses a file, and `--smoke` runs a tiny workflow check, not an evaluation.
An interrupted run does not save partial results. The `tuning_evaluation/results/` directory is
Git-ignored, so explicitly preserve results needed for the report or submission.

### Simple centroid agent

This baseline tracks the unweighted centroid, moves even during a dive, shoots
when no alien dives and shoots only nearby divers during attacks. Shooting has
priority over movement. Its original defaults are a shooting distance of 1.9
and movement tolerance of 0.5 cells. They remain unchanged by the script.

The initial grid uses distances 1.2–2.6 in steps of 0.2 and tolerances
0.3, 0.5 and 0.7: 24 configurations, each evaluated on game seeds 4000–4029.
The best five are refined with distance and tolerance offsets of -0.1, 0, and
+0.1, with invalid and duplicate combinations removed. Each refinement candidate
is evaluated on seeds 4100–4129. Only the best refinement candidate is evaluated
on the held-out seeds 5000–5099; those results do not affect selection.

Rank configurations by highest fraction reaching the cap, then highest mean
waves cleared, lowest mean lives lost, highest mean score, and finally lowest
mean ticks among capped games. Waves and score distinguish configurations when
none reaches the cap and all lose three lives. Exact ties favour the lower
shooting distance, then lower tolerance. A game that hits the step limit
is not counted as capped. The JSON includes every game, selection decisions and
summary statistics. To use the selected settings through the normal agent, pass
`--shoot-distance` and `--centroid-tolerance` to `python -m agents.simple_centroid_agent`.
The custom UI uses the original defaults.

### Random agent

The supplied random agent has no behaviour parameters to tune. Its random seed
is a reproducibility setting, not a parameter selected for performance. The
script evaluates it on game seeds 5000–5099. For each game, the agent's NumPy
random generator is also seeded with that game's seed; both seeds are recorded.
It invokes the supplied `DummyAgent.deliberate` method, including its fallback,
without changing the original agent.

## Shared protocol and common code

`common.py` defines the shared seed sets, FPS, wave cap and tick limit. It also
provides game execution, summaries and metadata for the two baseline scripts.
The weighted-centroid script uses the same shared constants and its own runner.

All three scripts use the unmodified professor's game logic, start at wave 1, use
one agent action followed by a 1/30-second tick, and stop on game over, 200
waves cleared (at wave 201), or 200,000 ticks. This matches the weighted
centroid tuning runner's synchronous direct-logic method. Game-over, cap and
step-limit outcomes are recorded separately. Results include score, waves,
lives lost, ticks, moves and shots, with sample standard deviations, ranges,
source hashes, seeds and environment. The same game seed supplies the same
initial random state, but different actions can change later events.

These are not full real-time professor-server evaluations. Verify selected
runs and reproducibility with the professor's server and normal WebSocket agents
before final claims. In particular, real-time scheduling can change outcomes.
No fixed seed set proves performance on every seed. Do not select or tune
models using the held-out results; if those results inform further changes,
reserve new final evaluation seeds. The tuned simple baseline is not the same
policy as its original defaults; label its selected settings in comparisons.

## Baseline development runs on 8 December 2026

The simple-agent search selected shooting distance **1.9** and tolerance **0.7**.
On game seeds 5000–5099, all 100 games ended in game over; mean waves cleared
were 6.09 (sample SD 2.28), mean score 1,267.7 (sample SD 533.01), and mean
lives lost 3. The random baseline also ended in game over in all 100 games:
mean waves cleared 1.48 (sample SD 0.72), mean score 223.5 (sample SD 120.90),
and mean lives lost 3. Both used the direct-logic method described above.

The random evaluation was repeated and all 100 game records matched exactly;
three selected simple-agent games were also repeated and matched. A short
professor-server connection check passed for the simple agent, but complete
live games and live reproducibility have not been verified.

The corrected results are `tuning_evaluation/results/simple-centroid-tuning-20261208-ranked.json`
and `tuning_evaluation/results/random-evaluation-20261208-final.json` (both Git-ignored).
An earlier simple-agent run used a flawed ranking that treated all zero-cap,
three-life-loss configurations as ties and selected parameters by order. Its
held-out results were inspected before the ranking was corrected; therefore
seeds 5000–5099 are no longer a completely untouched final test set for this
process. The superseded results file was removed. Reserve a new common held-out
set for the final unbiased comparison after all agent and analysis decisions.
