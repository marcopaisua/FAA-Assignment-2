# FAA Practical Assignment 2 — Space Invaders

Universidade de Aveiro · Fundamentos de Aprendizagem Automática · 2026/2027

Build and evaluate an agent for the professor's Space Invaders game.
The agent method and evaluation protocol are still to be decided.

## Repository structure

```text
.
├── Assignment Brief.pdf # Assignment brief
├── README.md            # Group project documentation
├── .gitignore           # Shared ignore rules
├── .editorconfig        # Shared text formatting defaults
└── template/            # Professor's game template
    ├── agents/          # Base, random and manual agents
    ├── server/          # Game logic, server and browser viewer
    ├── tests/           # Supplied unit tests
    ├── pyproject.toml   # Template dependencies and packaging
    ├── README.md        # Original instructions and architecture prompts
    └── LICENSE          # Original MIT licence
```

The template comes from [detiuaveiro/ai-space-invader-template](https://github.com/detiuaveiro/ai-space-invader-template).
The unused documentation workflow, template ignore file and decorative logo have
been removed. Game rules are unchanged. The viewer also supports browser keyboard controls.
Keep game rules unchanged so results remain comparable. Document any necessary fixes.
Future agent code belongs in `template/agents/`, as required by the brief.
Add evaluation scripts, results and figures when those parts are implemented.

## Setup

Requires Python 3.10 or newer. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ./template
```

Dependencies are declared in `template/pyproject.toml`. Installation and runtime
compatibility still need to be checked on the group's chosen environment.
Once verified, record the Python version and pin the resolved dependencies for
reproducible experiments.

## Run the supplied game

With the virtual environment active, start the server from `template/`:

```bash
cd template
python -m server.server --host 127.0.0.1 --seed 42
```

Open <http://localhost:8765/> and click **Play manually**. Use **A/D** or the
**left/right arrows** to move and **Space** to shoot. Hold a key to repeat.
Click the game canvas to restore keyboard focus if needed. Keyboard input clears
when the game loses focus. After Reset, click Start to resume.

Only one agent controls the player at a time. Stop any Python agent before
choosing manual play. Click **Stop playing** to release control; this resets the
current run, as disconnecting the terminal agent does.

To watch the random agent instead, stay in spectator mode and run the following
in a second terminal, from the repository root:

```bash
source .venv/bin/activate
cd template
python -m agents.dummy_agent --seed 42
```

The original terminal controls remain available through
`python -m agents.manual_agent` from `template/`.

The server seed controls game randomness; the dummy agent seed controls its
random actions. Record both, along with FPS and the evaluation stopping rule.

## Check the template

From the repository root, with the virtual environment active:

```bash
cd template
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

## Work to complete

- Define the problem, observations and objective.
- Implement a simple scripted baseline alongside the supplied random baseline.
- Choose and justify the main agent, its features and parameters.
- Define separate tuning and evaluation seeds, a fixed run budget and stopping rule.
- Compare score, waves cleared and lives lost over multiple seeds; report mean
  and spread and analyse failures.
- Include an agent diagram, game behaviour plot, baseline comparison with spread,
  and a learning curve or diagnostic plot. Caption and discuss every figure.
- Record the environment, commands, seeds and parameters needed to reproduce results.
- Document any template issues with reproduction steps.

For report figures, use Source Sans 3 and the group's agreed colour palette.
Check `Assignment Brief.pdf` for the full requirements before submission.
