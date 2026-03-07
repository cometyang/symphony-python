from __future__ import annotations

import argparse
import asyncio
import logging

import uvicorn

from .api import build_app
from .config import Config
from .orchestrator import Orchestrator


async def _run(cfg: Config, orch: Orchestrator) -> None:
    tasks = [asyncio.create_task(orch.run_forever())]

    if cfg.server_port is not None:
        app = build_app(orch)
        server = uvicorn.Server(uvicorn.Config(app, host=cfg.server_host, port=cfg.server_port, log_level="info"))
        tasks.append(asyncio.create_task(server.serve()))

    await asyncio.gather(*tasks)


def main() -> None:
    parser = argparse.ArgumentParser(description="Symphony Python orchestrator")
    parser.add_argument("--workflow", default="./WORKFLOW.md")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    cfg, prompt = Config.from_workflow(args.workflow)
    orch = Orchestrator(cfg, prompt)
    asyncio.run(_run(cfg, orch))


if __name__ == "__main__":
    main()
