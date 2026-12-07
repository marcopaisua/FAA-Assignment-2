# Centroid and proximity agent — design record

This document records the current scripted agent, why its decisions were made,
and what remains to be tested. The implementation is `agents/centroid_agent.py`.
It is a hand-designed baseline, not a trained policy.

## Problem and observations

The agent controls a ship moving horizontally. It receives the player position,
active aliens and their positions and dive flags, the wave number, game-over state
and legal actions. It chooses move east, move west, shoot, or no action. The game
allows one action per decision. `valid_actions` indicates whether shooting is
currently available and whether moves are legal. The server handles collisions,
shooting cooldown, scoring and progression.

The initial idea came from manual play: remain near the aliens' horizontal centre,
and shoot at an approaching diver at close range. The working hypothesis is that
a diver coming towards the ship can often be intercepted by a nearby shot. This is
not a guarantee; no horizontal alignment test, prediction or dodging is used.

## Current decision order

1. If the game is over or there are no active aliens, do nothing.
2. If at least one alien is diving, hold position. Shoot if a diver is within
   `shoot_distance` and shooting is legal; otherwise do nothing, including while
   the gun is cooling down. Consider every diver, not only the first.
3. If no alien is diving, move towards the height-weighted horizontal centroid.
   If it is within the tolerance, or the desired move is unavailable, do nothing.
   The agent does not shoot freely in any wave.

Distance is Euclidean, in game grid units:

```text
d_i = sqrt((x_i - x_player)^2 + (y_i - y_player)^2)
```

A diver triggers a shot when `d_i <= shoot_distance`. This deliberately uses
proximity alone, including for sideways approaches. A collision is not guaranteed:
the laser travels, the alien moves and the shot has a cooldown.

## Height-weighted centroid

Each active alien receives a weight based on its vertical height above the player:

```text
h_i = max(0, y_i - y_player)
w_i = 1 / (h_i + 1)
x_target = sum(w_i * x_i) / sum(w_i)
```

A lower alien has greater influence over the horizontal target. The one-cell
offset keeps weights finite while giving lower aliens greater influence.
The player moves one grid cell per action. The selected 0.4-cell tolerance can
cause back-and-forth movement near the midpoint between positions.

![Curves comparing height-based weights](figures/alien-height-weight-curves.png)

*Figure 1. Example weighting curves normalised to 1 at height 2 so their shapes
can be compared. Purple represents the previous offset 2; blue gives equal weight. The tuned offset 1 is not plotted. The
pink curve emphasises low aliens more strongly, while orange is flatter. The plot
clips the parts of the purple and pink curves above 1.6.*

The figure illustrates the more general family:

```text
w(h) = 1 / (h + c)^p
```

The current code uses `c = 1`, `p = 1`. Larger `p` emphasises lower aliens more;
larger positive `c` generally reduces their relative advantage. `p = 0` gives
equal weights. The plot normalises each curve by its weight at `h = 2`:
`[(2 + c) / (h + c)]^p`. That scaling does not change the centroid because the
same factor multiplies every alien's weight.

**Scope of the improvement:** the ship deliberately holds position during a
dive. Weighting therefore changes where it positions itself between attacks; it
does not cause the ship to follow a diver during an attack. It is an unverified
hypothesis that this positioning improves outcomes.

## Current parameters

| Parameter | Current value | Status |
|---|---:|---|
| Shooting distance | 1.9 cells | Selected by development tuning |
| Centroid tolerance | 0.4 cells | Selected by tuning; increases oscillation |
| Weight offset `c` | 1.0 cell | Selected by development tuning |
| Weight exponent `p` | 1 | Fixed; not tuned |

`--shoot-distance` and `--centroid-tolerance` are configurable when launching the
agent. The custom UI launches the defaults. The weight offset is configurable with `--weight-offset`; `--equal-weight` uses equal weights. The exponent is fixed at 1.
The policy itself is deterministic; its accepted `--seed` is for launcher
compatibility. The game server's seed controls game randomness.

## Decisions and observations

- **Initial positioning:** use the average horizontal position of active aliens,
  giving each equal weight. The user proposed this after manual play.
- **Close-range defence:** shoot based on proximity rather than horizontal
  alignment; the user observed that some angled divers are still hit at close range.
- **Hold during attacks:** stop chasing the centroid while any alien dives. This
  avoids moving the target while attempting a close-range interception. The game allows
  multiple simultaneous divers in later waves, but actual overlap has not been verified.
- **Free fire removed:** an earlier version fired without a diver in waves 1–3.
  The user later chose to remove that behaviour from all waves, keeping shots
  for nearby attackers. This change has not yet been benchmarked.
- **Movement tolerance:** reduced from 0.5 to 0.3, then tried at 0.4; the user
  observed jitter at 0.4 and chose 0.5 to cover the midpoint between grid cells.
- **Weighted positioning:** replace the equal-weight centroid with inverse-height
  weights so lower aliens influence the target more strongly. The `c = 2, p = 1`
  choice is a starting point, not a tuned result.
- **Thresholds:** a 3-cell shooting distance was used for initial development;
  the selected value is 1.9. A threshold-dependent test
  was removed at the user's request; other policy and boundary checks remain.
- **Manual observation:** the user reported reaching wave 64 without losing a life
  before the weighted formula was added. The exact run settings and raw logs were
  not recorded here, and the run was interrupted when the Mac locked. Treat this as
  an encouraging observation, not a verified benchmark or evidence for weighting.
- **Later manual observation:** the user reported that the agent reached wave 101
  without losing a life, then stopped the run with Reset. The run did not end in
  game over. Its exact settings and raw logs are not recorded, so this is an
  informal observation rather than a reproducible benchmark or confirmed automatic
  cap result.
- **Early smoke checks:** earlier fixed-step checks used different versions of the
  policy and a small set of seeds. They were debugging checks, not comparable final
  results. Those checks were not a formal evaluation; see the later headless development check.

## Simple scripted baseline

A separate `agents/simple_centroid_agent.py` baseline gives every active alien
an equal weight and tracks their mean x position even during a dive. With no
diver, it shoots whenever shooting is legal; during a dive, it shoots only
when an attacker is within the weighted agent's default distance (currently
1.9 cells). It continues tracking during attacks, including while waiting to
shoot. A 0.5-cell deadband prevents jitter, and shooting takes priority over
movement. This replaces the earlier version that fired freely during dives;
the user observed that version lost quickly. This compares several differences,
not weighting alone. Neither version has been formally benchmarked.

## 100-seed headless development check

The current weighted centroid policy was evaluated on game seeds 3000–3099,
starting each game at wave 1 and using its default 1.9-cell shooting distance
and 0.5-cell movement tolerance. A separate runner used the professor's
unmodified `SpaceInvaders` game logic, applying one agent action then advancing
one 1/30-second tick. Games stopped at 100 waves cleared (start of wave 101),
game over, or a 120,000-tick safety limit; all outcomes were recorded.

All 100 runs reached the 100-wave cap: 87 lost no lives, 12 lost one and one
(seed 3030) lost two. None ended in game over or hit the safety limit. Mean
score at the cap was 24,889.1 (sample standard deviation 31.53; range 24,720–
24,900); mean lives lost was 0.14 (sample standard deviation 0.38). Every run
was repeated once and reproduced exactly by seed for score, waves cleared,
lives lost, step count and ending under this headless method.

Raw per-seed CSVs, source hashes and environment metadata are stored in the
Git-ignored `runs/centroid-seeds-3000-3099-20261206-run1/` and `-repeat/`
folders, together with a snapshot of the runner used for each check. Those
ignored local artifacts are not included automatically when sharing the repository.

This is a capped development check, not a proof of success on every seed or an
unlimited run. Direct synchronous action/tick execution does not validate
real-time WebSocket scheduling or end-to-end live reproducibility. A formal
baseline comparison and reference-server evaluation are still needed.

## 200-wave tuning and held-out check

A two-stage grid selected shooting distance 1.9, tolerance 0.4 and weight offset
1.0 using development seeds 4000–4029 and 4100–4129. On held-out seeds
5000–5099, all 100 direct-logic games cleared 200 waves: 78 lost no lives, 20
lost one and two lost two. Mean lives lost was 0.24 (sample SD 0.474), mean
score 49,879.5 (sample SD 40.96), and mean steps 93,403.93 (sample SD 14.89).
No game ended in defeat or hit the 200,000-tick safety limit.

The 0.4 tolerance causes substantially more movement than 0.5: on the same
30 refinement seeds with distance 1.9 and offset 1, the means were 15,015 and
6,583 moves, and mean lives lost were 0.167 and 0.267 respectively. Movement
was recorded but not used to select the winner. The previous default was
1.9/0.5/2; it was not evaluated on the held-out seeds, so the tuning results
alone do not establish an improvement over that baseline.

Results and source hashes are in the Git-ignored local file
`runs/centroid-tuning-20261207.json`. The agent defaults were changed after the
run, so its current file hash differs from the recorded hash; the tested
configurations were passed explicitly to the policy. See the [tuning
procedure](../tuning/centroid_tuning.md). These are direct-logic results, not
verified live-server results.

## Evaluation and tuning to do

Compare the current weighted policy with the previous equal-weight policy and the
supplied random agent under the same protocol. The brief asks for score, waves
cleared and lives lost over multiple seeds, including spread. The agreed cap is 200 waves cleared (stop at the beginning of wave 201 for a
normal wave-1 start). Record score, waves cleared, lives lost, and whether each
run reached the cap or ended by game over. Report the number of capped runs with
aggregate results. Seed count and metric summaries still need to be chosen.

The formal cap has not yet been implemented in a professor-server evaluation
runner. The optional custom UI cap is for interactive testing.

Compare the selected agent with random and simple scripted baselines on the
same held-out seeds and protocol. Also analyse missed shots,
attacks during cooldown, multiple divers and whether weighted positioning helps.

Use the professor server without a viewer for formal runs, at the agreed default
30 FPS (simulation step 1/30 second), with the same
agent transport and stopping rule for each method. Record game and agent seeds,
environment, code revision and parameter values. Real-time WebSocket scheduling
can affect action timing, so reproducibility must be measured, not assumed. The
custom starting-wave control is a debugging shortcut: score and checkpoint begin
at zero, unlike a normal run reaching that wave.

The assignment also permits learning or optimisation methods as a main approach.
Whether to extend this scripted controller with one is still undecided.
