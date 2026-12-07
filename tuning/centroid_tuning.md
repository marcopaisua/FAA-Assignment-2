# Centroid parameter tuning

Run from the repository root after activating the project environment:

```bash
caffeinate -i python tuning/centroid_tuning.py --workers 4
```

This produces one new JSON file in `runs/` after all stages finish. Existing
files are not overwritten. An interrupted or failed run does not save partial
results and must be restarted. `--output path.json` chooses a new destination;
`--smoke` tests the workflow with tiny budgets and is not an evaluation.

## Procedure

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
