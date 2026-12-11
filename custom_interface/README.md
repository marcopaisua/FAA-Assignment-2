# Custom interface

The custom version adds a redesigned viewer, browser controls, agent selection,
pause/resume and session history. Its server subclasses the professor's server
and uses the shared game logic and agents.

From the repository root, with the virtual environment active:

```bash
python -m custom_interface.server --host 127.0.0.1 --seed 42
```

For the separate hard mode, add `--difficulty hard` to the command. The page
label and session history identify the selected mode. Hard mode increases dive
pressure after wave 5 and uses continuous formation motion. It runs at the same
30 FPS default as standard mode. See [hard-mode rules](../README.md#hard-mode).

Open <http://localhost:8765/>, select Manual or an agent, and press Play. Register
new launchable agents in `AUTOMATIC_AGENTS` in `custom_interface/server.py`; put
their implementations in `agents/`.

See the [root README](../README.md) for controls, evaluation limitations and the
professor version.


## Group Identification
Fill in before submitting.

| Number | Name | E-mail |
|---|---|---|
|137083 | Marco Pais| marco.cruz.pais@ua.pt|
| 119873| Carlos Ramos| carlosarmando@ua.pt|
| 137105| Diogo Joaquim| diogo.joaquim@ua.pt|

- Group number: 
- Course and academic year: Mestrado em Robótica e Sistemas Inteligentes 2026/2027

## Agent Architecture
Fill in: describe the agent your group built. Keep each answer short and concrete.

### 1. Overview
- Type of agent (reactive, model-based, goal-based, utility-based, learning, hybrid) and why:

### 2. Perception
- Which fields of the state does the agent use (`player_x`, `aliens`, `lasers`, `valid_actions`, ...)?
- Derived features (distances, danger zones, predicted alien positions, ...):

### 3. Decision Making
- Algorithm (rules, search, heuristics, evolved controller, ...):
- Priorities when goals conflict (dodge, shoot, reposition):

### 4. Actions
- How the agent chooses between `move WEST`, `move EAST`, `shoot` and doing nothing:

### 5. Parameters and Training (if any)
- Tuned or learned parameters, method, seed used (`--seed`):

### 6. Results
| Seed | Waves cleared | Final score | Lives lost |
|---|---|---|---|
| | | | |

### 7. Limitations and Future Work
-

### 8. Run Instructions
```bash
python3 -m agents.<your_agent>
```