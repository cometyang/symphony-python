# Symphony Python (rewrite)

A Python rewrite of key Symphony concepts from https://github.com/openai/symphony:
- workflow-driven config (`WORKFLOW.md`)
- tracker polling + bounded concurrency orchestration
- per-issue isolated workspaces
- agent subprocess execution with retry scheduling
- structured logs + status API
- SQLite state persistence for runs/webhook queue
- webhook ingestion mode (`/webhook/linear`)

## Quick start

```bash
cd symphony-python
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m symphony_py.cli --workflow ./WORKFLOW.md
```

## API (Phase 2)
When `server.port` is set in `WORKFLOW.md`:
- `GET /health`
- `GET /state` (runtime snapshot + recent persisted runs)
- `POST /webhook/linear` with body:
  ```json
  { "issue_identifier": "ABC-123", "source": "linear", "payload": {} }
  ```

## Notes
- This is a practical rewrite scaffold, not a full feature parity port.
- `LinearTracker` is included with core read operations; ticket writes are intentionally minimal.
