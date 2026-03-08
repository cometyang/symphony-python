from __future__ import annotations

from pathlib import Path
import os
import re
import shutil


class WorkspaceManager:
    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for_issue(self, identifier: str) -> Path:
        safe = re.sub(r"[^a-zA-Z0-9._-]", "_", identifier or "issue")
        p = (self.root / safe).resolve()
        self._validate_within_root(p)
        return p

    def ensure(self, identifier: str) -> tuple[Path, bool]:
        p = self.path_for_issue(identifier)
        created = False
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            created = True
        return p, created

    def remove(self, identifier: str) -> None:
        p = self.path_for_issue(identifier)
        if p.exists():
            shutil.rmtree(p)

    def _validate_within_root(self, p: Path) -> None:
        if p == self.root:
            raise RuntimeError("workspace path cannot equal root")
        if not str(p).startswith(str(self.root) + os.sep):
            raise RuntimeError("workspace escapes root")
