from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from .orchestrator import Orchestrator


class WebhookPayload(BaseModel):
    issue_identifier: str
    source: str = "linear"
    payload: dict = {}


def build_app(orchestrator: Orchestrator) -> FastAPI:
    app = FastAPI(title="symphony-python", version="0.2.0")

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    @app.get("/state")
    async def state() -> dict:
        return {
            "runtime": orchestrator.snapshot(),
            "recent_runs": await orchestrator.store.recent_runs(30),
        }

    @app.post("/webhook/linear")
    async def webhook_linear(body: WebhookPayload) -> dict:
        await orchestrator.store.enqueue_webhook(body.source, body.issue_identifier, body.payload)
        return {"queued": True, "issue_identifier": body.issue_identifier}

    return app
