# Custom interface

The custom version adds a redesigned viewer, browser controls, agent selection,
pause/resume and session history. Its server subclasses the professor's server
and uses the shared game logic and agents.

From the repository root, with the virtual environment active:

```bash
python -m custom_interface.server --host 127.0.0.1 --seed 42
```

Open <http://localhost:8765/>, select Manual or an agent, and press Play. Register
new launchable agents in `AUTOMATIC_AGENTS` in `custom_interface/server.py`; put
their implementations in `agents/`.

See the [root README](../README.md) for controls, evaluation limitations and the
professor version.
