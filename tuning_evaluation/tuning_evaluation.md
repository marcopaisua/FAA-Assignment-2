# Tuning and evaluation

These scripts test the agents using the professor's game logic. They run games
faster than real time without starting the server or opening the browser. The
results help us develop the agents; the final comparison and full-game checks
on the professor's server are still to be done.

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
on other systems. Each command:

- Runs several games at once and shows progress.
- Writes one new JSON file in `tuning_evaluation/results/` **after completion**;
  it does not overwrite existing files. If interrupted, the run must restart.
- Accepts `--output path.json` for a new destination and `--smoke` for a small
  workflow check. Smoke results are not an evaluation.

Git ignores the results folder, so its files are not included in commits. Keep
the files needed for the report and submission. Each result records the source
files and their hashes so we can identify the code used.

## Shared protocol and seed policy

A seed is a number that controls the game's randomness. Different seeds give us
different games. Use the same game seeds when comparing agents. If an agent also
uses randomness, record its seed too.

`common.py` defines three separate seed groups:

| Group | Game seeds | Purpose |
|---|---|---|
| **Training** | 0–999 | Games or demonstrations for a future learned agent |
| **Development** | 1000–1999 | Tune settings and make decisions; never use as the final test |
| **Final evaluation** | 2000–2999 | Reserved for final comparison after decisions are fixed |

The tuning scripts use 1000–1029 for the first search, 1100–1129 for the second
search and 1500–1599 to check the selected settings. All are development seeds.
We plan to compare the finished agents on 2000–2099 for the final report.
Both checks use different games from tuning. We can make changes based on the
development check; final results are for reporting the finished agents.

The random agent has its own random-number generator. For each game, the script
uses the same seed number for the game and the agent and records both. They are
separate generators; using the same number does not prove their random streams
are independent. Record any other random seeds used by future learned agents.

The scripts stop after the development check; **they do not run the final seeds**.
A separate final evaluation still needs to be added. If final results lead us to
change an agent, use a fresh final set to assess the revised agent. Seed 42 in
play commands is just an example. The professor's original tests use their own
seeds and are not part of the evaluation.

All three scripts start at wave 1 and use the unchanged game logic. They apply
one action, then advance the game by one tick (1/30 second). A game stops when
the player loses, clears 200 waves or reaches 200,000 ticks. `common.py` runs
and summarises games for the simple and random agents. The weighted agent has
its own runner using the same settings.

For each game, the results include its seed, ending, score, waves cleared,
lives lost, ticks, moves and shots. The summaries include averages, sample
standard deviations, ranges and counts, plus the settings and environment used.

The same seed starts the game with the same random state, but different actions
can lead to different events. The server and agent also run independently, so
real-time connection timing may change results. Repeat selected games through
the professor's server and report any differences from these fast runs.

## Weighted centroid

The agent holds during dives, shoots nearby divers and otherwise follows the
height-weighted alien centroid. Current defaults are shooting distance 1.9,
tolerance 0.4 and weight offset 1. See the [design record](../docs/agent-design.md).

1. Test 96 combinations: shooting distance 1.2–2.6 in steps of 0.2; movement
   tolerance 0.3, 0.5 or 0.7; weight offset 1, 2 or 4, or equal weights. The
   current 1.9 distance is not separately included in this initial grid.
2. Refine the five best: test distance and tolerance at each selected value and
   ±0.1 while retaining its weight choice. Remove invalid and duplicate combinations.
3. Evaluate only the best refined configuration on the development-check seeds.

Rank configurations by: (1) the highest percentage reaching the cap, (2) the
fewest lives lost on average, then (3) the fewest ticks on average among games
that reached the cap. If none reach the cap, the third measure is tied. Break
remaining ties by lower distance, tolerance and weight offset, in that order;
equal weighting comes before numeric offsets.

The current starting values are **1.9 / 0.4 / 1**. A new search will evaluate
the parameter grid under the seed policy above.

## Simple centroid

This baseline tracks the unweighted centroid, moves even during dives, shoots
when no alien dives and shoots only nearby divers during attacks. Shooting has
priority over movement. Its unchanged defaults are distance 1.9 and tolerance 0.5.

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

The script reports its selected configuration without changing the agent's
current defaults. To run a chosen configuration, pass `--shoot-distance` and
`--centroid-tolerance` to `python -m agents.simple_centroid_agent`. The custom
UI uses the defaults.

## Random baseline

The supplied random agent has **no behaviour parameters to tune**. The script
calls its original `DummyAgent.deliberate` method. For each game, the agent's
NumPy random generator is seeded with the game seed; both seeds are recorded.

Run the script to generate development-check evidence. Use the reserved final
seeds only after the agents and evaluation protocol have been fixed.
