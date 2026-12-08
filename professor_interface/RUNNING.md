# Run the professor version

This folder preserves the reference server, original viewer, tests, licence,
assets, README and packaging file. The supplied agents are stored once in the
repository's shared `agents/` folder. `professor_interface/README.md` is the original upstream
README, so its original paths differ from our repository layout.

Install from the repository root using the root `pyproject.toml`.
Then, from the repository root with the virtual environment active:

```bash
python -m professor_interface.server.server --host 127.0.0.1 --seed 42
```

Open <http://localhost:8765/> for the original viewer. In another terminal, from
the repository root, activate the same environment and run a shared agent:

```bash
python -m agents.dummy_agent --seed 42
```

Use `python -m agents.manual_agent` for the supplied terminal keyboard controls.
Run one game version at a time on port 8765.
