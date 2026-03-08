from __future__ import annotations

from pathlib import Path
import re
import yaml


class WorkflowError(RuntimeError):
    pass


def load_workflow(path: str) -> tuple[dict, str]:
    p = Path(path)
    if not p.exists():
        raise WorkflowError(f"Workflow file not found: {path}")
    text = p.read_text(encoding="utf-8")

    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, flags=re.S)
    if not m:
        return {}, text.strip()

    front, body = m.group(1), m.group(2)
    data = yaml.safe_load(front) or {}
    if not isinstance(data, dict):
        raise WorkflowError("Workflow front matter must be a mapping")
    return data, body.strip()
