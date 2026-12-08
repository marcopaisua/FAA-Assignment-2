# Custom version

Redesigned viewer, browser keyboard input, agent selection, pause/resume and session history.
The server subclasses `professor_interface.server.server.SpaceInvadersGameServer`; game physics are shared.

From the repository root, with the virtual environment active:

```bash
python -m custom_interface.server --host 127.0.0.1 --seed 42
```

Open <http://localhost:8765/>. Select Manual or a shared agent and press Play.
Register new launchable agents in `AUTOMATIC_AGENTS` in `custom_interface/server.py`.
Their implementation belongs in the shared `agents/` folder.

Use the professor version without the browser for formal measurements. See the root README.
