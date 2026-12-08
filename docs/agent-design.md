# Centroid and proximity agent — design record

This document explains the scripted centroid agent, its settings and what still
needs testing. Its code is in `agents/centroid_agent.py`. The rules are written
by hand; the agent does not learn during a game.

## Problem and observations

The agent controls a ship moving horizontally. It receives the player position,
active aliens and their positions and dive flags, the wave number, game-over state
and legal actions. It chooses move east, move west, shoot, or no action. The game
allows one action per decision. `valid_actions` indicates whether shooting is
currently available and whether moves are legal. The server handles collisions,
shooting cooldown, scoring and progression.

The idea is to stay near the horizontal centre of the aliens and shoot when a
diving alien gets close. This may intercept the alien, but it does not guarantee
a hit. The agent does not check horizontal alignment, predict movement or dodge.

## Current decision order

1. If the game is over or there are no active aliens, do nothing.
2. If at least one alien is diving, hold position. Shoot if a diver is within
   `shoot_distance` and shooting is legal; otherwise do nothing, including while
   the gun is cooling down. Consider every diver, not only the first.
3. If no alien is diving, move towards the height-weighted horizontal centroid.
   If it is within the tolerance, or the desired move is unavailable, do nothing.
   The agent does not shoot freely in any wave.

Distance is the straight-line distance in game grid units:

```text
d_i = sqrt((x_i - x_player)^2 + (y_i - y_player)^2)
```

The agent shoots when `d_i <= shoot_distance` and shooting is available. It uses
only distance, even when the alien approaches from the side. A hit is not
guaranteed: the laser takes time to travel, the alien moves, and shots have a cooldown.

## Height-weighted centroid

Each active alien receives a weight based on its vertical height above the player:

```text
h_i = max(0, y_i - y_player)
w_i = 1 / (h_i + 1)
x_target = sum(w_i * x_i) / sum(w_i)
```

A lower alien has greater influence over the horizontal target. The one-cell
offset keeps weights finite while giving lower aliens greater influence.
The ship moves one grid cell per action. With the current tolerance of 0.4 cells,
it can move back and forth when the target is near the midpoint between cells.

![Curves comparing height-based weights](figures/alien-height-weight-curves.png)

*Figure 1. Example weighting curves normalised to 1 at height 2 so their shapes
can be compared. Purple represents offset 2; blue gives equal weight.
The current offset 1 is not plotted. Pink emphasises low aliens more strongly,
while orange is flatter. The plot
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

The ship holds position during a dive, so weighting affects where it moves
between attacks. Whether weighting improves results still needs to be tested.

## Current parameters

| Parameter | Current value | Status |
|---|---:|---|
| Shooting distance | 1.9 cells | Starting value; assess in the new search |
| Centroid tolerance | 0.4 cells | Starting value; can cause oscillation |
| Weight offset `c` | 1.0 cell | Starting value; assess in the new search |
| Weight exponent `p` | 1 | Fixed; not tuned |

`--shoot-distance` and `--centroid-tolerance` are configurable when launching the
agent. The custom UI launches the defaults. Use `--weight-offset` to set the
offset or `--equal-weight` for equal weights. The exponent is fixed at 1.
The policy itself is deterministic; its accepted `--seed` is for launcher
compatibility. The game server's seed controls game randomness.

## Simple scripted baseline

A separate `agents/simple_centroid_agent.py` baseline gives every active alien
an equal weight and tracks their mean x position even during a dive. With no
diver, it shoots whenever shooting is legal; during a dive, it shoots only
when an attacker is within the weighted agent's default distance (currently
1.9 cells). It continues tracking during attacks, including while waiting to shoot. It stops
moving within 0.5 cells of the target, and shooting takes priority over moving.
The two policies differ in several ways, so a comparison cannot show the effect
of weighting alone.

## Tuning

The current parameters are starting values. The [tuning guide](../tuning_evaluation/tuning_evaluation.md)
explains the search, evaluation method and seeds. A tolerance of 0.4 can cause
back-and-forth movement near cell boundaries.

## Remaining evaluation

- Compare the selected agent with the random and simple scripted baselines
  using the same seeds, game, timing and stopping rule. Report score, waves,
  lives lost and spread; identify cap hits, defeats and safety-limit hits.
- Use the reserved common final game seeds 2000–2099 only after agent and
  protocol decisions. Verify the final seeds have not influenced those decisions.
- Repeat selected games through the professor's real-time server and normal
  agent connection. Check reproducibility and report differences from the fast
  direct-logic runner. The server does not yet enforce the 200-wave cap.
- Analyse missed shots, cooldowns, overlapping divers and whether weighting
  helps. The custom starting-wave shortcut is not equivalent to reaching that
  wave naturally because score and checkpoint begin at zero.

See the [README](../README.md#remaining-work) for the full assignment checklist.
