from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Issue:
    id: str
    identifier: str
    title: str
    description: str | None = None
    state: str = "Todo"
    priority: int | None = None
    labels: list[str] = field(default_factory=list)
    url: str | None = None


@dataclass
class RunEntry:
    issue_id: str
    identifier: str
    attempt: int = 0
    workspace: str = ""
    status: str = "running"
    error: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)
