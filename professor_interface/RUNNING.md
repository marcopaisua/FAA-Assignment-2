# Run the professor interface

This folder preserves the reference server, viewer, tests, licence, assets,
README and packaging file. The supplied agents are shared in `agents/`.
`professor_interface/README.md` is the unchanged upstream README; its original
paths differ from this repository's layout.

Install from the repository root using the root `pyproject.toml`. With the virtual
environment active, start the server from the repository root:

```bash
python -m professor_interface.server.server --host 127.0.0.1 --seed 42
```

Open <http://localhost:8765/> for the original viewer. In another terminal,
activate the same environment and connect an agent:

```bash
python -m agents.dummy_agent --seed 42
```

Use `python -m agents.manual_agent` for terminal keyboard controls. Run only one
server on port 8765 at a time.
