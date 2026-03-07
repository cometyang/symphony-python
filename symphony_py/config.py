from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

from .workflow import load_workflow


@dataclass
class Config:
    tracker_kind: str = "linear"
    tracker_endpoint: str = "https://api.linear.app/graphql"
    tracker_api_key: str | None = None
    tracker_project_slug: str | None = None
    active_states: list[str] = None  # type: ignore
    terminal_states: list[str] = None  # type: ignore

    poll_interval_ms: int = 30_000
    workspace_root: str = "/tmp/symphony_workspaces"

    max_concurrent_agents: int = 10
    max_turns: int = 20
    max_retry_backoff_ms: int = 300_000

    codex_command: str = "codex app-server"

    state_db_path: str = "./.symphony_py.db"
    server_host: str = "127.0.0.1"
    server_port: int | None = None

    @staticmethod
    def from_workflow(path: str) -> tuple["Config", str]:
        cfg_raw, prompt = load_workflow(path)
        tracker = cfg_raw.get("tracker", {})
        polling = cfg_raw.get("polling", {})
        workspace = cfg_raw.get("workspace", {})
        agent = cfg_raw.get("agent", {})
        codex = cfg_raw.get("codex", {})
        state = cfg_raw.get("state", {})
        server = cfg_raw.get("server", {})

        cfg = Config(
            tracker_kind=tracker.get("kind", "linear"),
            tracker_endpoint=tracker.get("endpoint", "https://api.linear.app/graphql"),
            tracker_api_key=_env_or_val(tracker.get("api_key"), "LINEAR_API_KEY"),
            tracker_project_slug=tracker.get("project_slug"),
            active_states=tracker.get("active_states", ["Todo", "In Progress"]),
            terminal_states=tracker.get("terminal_states", ["Done", "Closed", "Cancelled", "Duplicate"]),
            poll_interval_ms=int(polling.get("interval_ms", 30_000)),
            workspace_root=_expand_path(workspace.get("root", "/tmp/symphony_workspaces")),
            max_concurrent_agents=int(agent.get("max_concurrent_agents", 10)),
            max_turns=int(agent.get("max_turns", 20)),
            max_retry_backoff_ms=int(agent.get("max_retry_backoff_ms", 300_000)),
            codex_command=codex.get("command", "codex app-server"),
            state_db_path=_expand_path(state.get("db_path", "./.symphony_py.db")),
            server_host=server.get("host", "127.0.0.1"),
            server_port=(int(server["port"]) if server.get("port") is not None else None),
        )
        return cfg, prompt


def _expand_path(path: str) -> str:
    return str(Path(os.path.expandvars(os.path.expanduser(path))).resolve())


def _env_or_val(value: str | None, env_name: str) -> str | None:
    if value and value.startswith("$"):
        return os.getenv(value[1:])
    return value or os.getenv(env_name)
