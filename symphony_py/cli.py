from __future__ import annotations

import argparse
import asyncio
import logging

from .config import Config
from .orchestrator import Orchestrator


def main() -> None:
    parser = argparse.ArgumentParser(description="Symphony Python orchestrator")
    parser.add_argument("--workflow", default="./WORKFLOW.md")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    cfg, prompt = Config.from_workflow(args.workflow)
    orch = Orchestrator(cfg, prompt)
    asyncio.run(orch.run_forever())


if __name__ == "__main__":
    main()
