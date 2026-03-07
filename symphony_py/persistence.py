from __future__ import annotations

import json
import time
from pathlib import Path

import aiosqlite


class StateStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = str(Path(db_path).resolve())

    async def init(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
            CREATE TABLE IF NOT EXISTS runs (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              issue_id TEXT,
              identifier TEXT,
              status TEXT,
              attempt INTEGER,
              workspace TEXT,
              error TEXT,
              meta_json TEXT,
              created_at REAL
            )
            """)
            await db.execute("""
            CREATE TABLE IF NOT EXISTS webhook_queue (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              source TEXT,
              issue_identifier TEXT,
              payload_json TEXT,
              created_at REAL
            )
            """)
            await db.commit()

    async def record_run(self, *, issue_id: str, identifier: str, status: str, attempt: int, workspace: str, error: str | None, meta: dict) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO runs(issue_id,identifier,status,attempt,workspace,error,meta_json,created_at) VALUES(?,?,?,?,?,?,?,?)",
                (issue_id, identifier, status, attempt, workspace, error, json.dumps(meta), time.time()),
            )
            await db.commit()

    async def enqueue_webhook(self, source: str, issue_identifier: str, payload: dict) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO webhook_queue(source,issue_identifier,payload_json,created_at) VALUES(?,?,?,?)",
                (source, issue_identifier, json.dumps(payload), time.time()),
            )
            await db.commit()

    async def drain_webhook_issue_identifiers(self, limit: int = 100) -> list[str]:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute("SELECT id, issue_identifier FROM webhook_queue ORDER BY id ASC LIMIT ?", (limit,))
            rows = await cur.fetchall()
            if not rows:
                return []
            ids = [r[0] for r in rows]
            identifiers = [r[1] for r in rows if r[1]]
            await db.executemany("DELETE FROM webhook_queue WHERE id=?", [(i,) for i in ids])
            await db.commit()
            return identifiers

    async def recent_runs(self, limit: int = 30) -> list[dict]:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                "SELECT issue_id,identifier,status,attempt,workspace,error,meta_json,created_at FROM runs ORDER BY id DESC LIMIT ?",
                (limit,),
            )
            rows = await cur.fetchall()
        out = []
        for r in rows:
            out.append({
                "issue_id": r[0], "identifier": r[1], "status": r[2], "attempt": r[3],
                "workspace": r[4], "error": r[5], "meta": json.loads(r[6] or "{}"), "created_at": r[7]
            })
        return out
