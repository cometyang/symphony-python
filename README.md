# Symphony Python (rewrite)

A Python rewrite of key Symphony concepts from https://github.com/openai/symphony:
- workflow-driven config (`WORKFLOW.md`)
- tracker polling + bounded concurrency orchestration
- per-issue isolated workspaces
- agent subprocess execution with retry scheduling
- structured logs + simple status snapshot

## Quick start

```bash
cd symphony-python
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m symphony_py.cli --workflow ./WORKFLOW.md
```

## Notes
- This is a practical rewrite scaffold, not a full feature parity port.
- `LinearTracker` is included with core read operations; ticket writes are intentionally minimal.
