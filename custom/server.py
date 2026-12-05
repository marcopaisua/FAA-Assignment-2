"""Optional browser controls. Use professor.server.server unchanged for formal evaluation."""
import asyncio
import contextlib
import logging
import sys
from pathlib import Path
from typing import Any

from aigf import interface
from professor.server.server import DEFAULT_FPS, SpaceInvadersGameServer, parse_args

VIEWER_DIR = Path(__file__).resolve().parent / "viewer"

# Explicit modules only: never execute a command supplied by the browser.
AUTOMATIC_AGENTS = {"random": ("Random agent", "agents.dummy_agent")}


class BrowserGameServer(SpaceInvadersGameServer):
    def __init__(self, seed: int | None = None, fps: int = DEFAULT_FPS,
                 agent_uri: str = "ws://127.0.0.1:8765/ws") -> None:
        super().__init__(seed=seed, fps=fps)
        self.static_dirs = [str(VIEWER_DIR)]
        self.agent_uri = agent_uri
        self.run_id = 0
        self.control_mode: str | None = None
        self.agent_name: str | None = None
        self.control_error: str | None = None
        self.agent_process: asyncio.subprocess.Process | None = None
        self._process_task: asyncio.Task | None = None
        self._connected = asyncio.Event()
        self._starting = False
        self.paused = False
        self._idle_pending = False
        self._cleanup_tasks: set[asyncio.Task] = set()

    async def on_player_connect(self, player_id: int) -> None:
        if self.player_id is None:
            self.game.reset_game()
            self.run_id += 1
            self.control_mode = "automatic" if self._starting else "external"
            if not self._starting:
                self.agent_name = "External agent"
            self._starting = False
            self._connected.set()
        await super().on_player_connect(player_id)

    async def on_handshake(self, player_id: int, data: dict[str, Any]) -> None:
        if player_id == self.player_id and data.get("name") == "Browser keyboard":
            self.control_mode = "manual"
            self.agent_name = "Manual"

    async def on_player_disconnect(self, player_id: int) -> None:
        if self.player_id == player_id:
            if self.game.game_over:
                self.player_id = None
                self.state = interface.GameState.LOBBY
            else:
                await self.on_reset_sim()

    async def _reap(self, process: asyncio.subprocess.Process) -> None:
        try:
            await asyncio.wait_for(process.wait(), timeout=2)
        except asyncio.TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                process.kill()
            await process.wait()

    def _release_process(self) -> None:
        process = self.agent_process
        self.agent_process = None
        self._starting = False
        if process is not None:
            if process.returncode is None:
                with contextlib.suppress(ProcessLookupError):
                    process.terminate()
            task = asyncio.create_task(self._reap(process))
            self._cleanup_tasks.add(task)
            task.add_done_callback(self._cleanup_tasks.discard)

    async def _watch_process(self, process: asyncio.subprocess.Process) -> None:
        try:
            await asyncio.wait_for(self._connected.wait(), timeout=5)
            await process.wait()
            message = "Automatic agent exited. Choose a play mode to try again."
        except asyncio.TimeoutError:
            message = "Automatic agent did not connect. Check its environment and try again."
        if self.agent_process is process:
            self._release_process()
            self.player_id = None
            self.paused = False
            self.control_error = message
            # Let the framework broadcast the failure on its next normal tick.
            self._idle_pending = True
            self.state = interface.GameState.RUNNING

    async def on_reset_sim(self) -> None:
        self._release_process()
        self.player_id = None
        self.control_mode = None
        self.agent_name = None
        self.control_error = None
        self.paused = False
        self._idle_pending = False
        await super().on_reset_sim()

    async def process_action(self, player_id: int, action: dict[str, Any]) -> None:
        if player_id == 0:
            command = action.get("action")
            if command == "play_automatic" and self.player_id is None and not self._starting:
                selected = action.get("agent")
                if selected not in AUTOMATIC_AGENTS:
                    return
                await self.on_reset_sim()
                label, module = AUTOMATIC_AGENTS[selected]
                self.agent_name = label
                self.control_mode = "automatic"
                self._starting = True
                self._connected.clear()
                arguments = [sys.executable, "-m", module, "--uri", self.agent_uri]
                if self.game.seed is not None:
                    arguments += ["--seed", str(self.game.seed)]
                try:
                    self.agent_process = await asyncio.create_subprocess_exec(
                        *arguments, cwd=str(Path(__file__).resolve().parents[1]),
                        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
                    )
                except OSError:
                    self._starting = False
                    self.control_error = "Could not launch the selected agent."
                else:
                    self._process_task = asyncio.create_task(self._watch_process(self.agent_process))
                # No physics advance until a real agent connects.
                self.state = interface.GameState.RUNNING
                return
            if (command in {"pause_play", "resume_play"}
                    and self.player_id is not None and not self.game.game_over
                    and self.control_mode in {"manual", "automatic"}
                    and action.get("run_id") == self.run_id):
                self.paused = command == "pause_play"
                self.state = interface.GameState.LOBBY if self.paused else interface.GameState.RUNNING
                return
        await super().process_action(player_id, action)

    async def tick(self, dt: float) -> None:
        if self._idle_pending or (self.control_error and self.player_id is None):
            self._idle_pending = False
            self.state = interface.GameState.LOBBY
            return
        # All active-game physics and action processing use the reference server.
        await super().tick(dt)
        if self.game.game_over:
            self.paused = False
            self._release_process()
            self.player_id = None

    def get_agent_state(self, player_id: int) -> dict[str, Any]:
        # Return the original observation schema, without viewer-only metadata.
        return super().get_state()

    def get_state(self) -> dict[str, Any]:
        return {
            **super().get_state(),
            "ui_controls": True, "run_id": self.run_id, "paused": self.paused,
            "control_mode": self.control_mode, "agent_name": self.agent_name,
            "run_seed": self.game.seed, "automatic_pending": self._starting,
            "control_error": self.control_error,
            "available_agents": [{"id": key, "name": name} for key, (name, _) in AUTOMATIC_AGENTS.items()],
        }

    async def shutdown(self) -> None:
        self._release_process()
        if self._process_task is not None:
            self._process_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._process_task
        if self._cleanup_tasks:
            await asyncio.gather(*self._cleanup_tasks)


def main() -> None:
    from aigf.main import serve_game_instance
    args = parse_args()
    host = "127.0.0.1" if args.host in {"0.0.0.0", "::"} else args.host
    if ":" in host:
        host = f"[{host}]"
    game = BrowserGameServer(seed=args.seed, fps=args.fps, agent_uri=f"ws://{host}:{args.port}/ws")

    async def serve() -> None:
        try:
            await serve_game_instance(game, args.host, args.port)
        finally:
            await game.shutdown()
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        logging.info("Browser play server stopped.")


if __name__ == "__main__":
    main()
