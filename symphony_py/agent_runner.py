from __future__ import annotations

import asyncio
import time

from .models import Issue
from .prompt_builder import build_prompt


class AgentRunner:
    def __init__(self, command: str, max_turns: int = 20) -> None:
        self.command = command
        self.max_turns = max_turns

    async def run(self, issue: Issue, workspace: str, prompt_template: str) -> dict:
        started = time.time()
        turn = 0
        last_rc = 0

        while turn < self.max_turns:
            turn += 1
            prompt = build_prompt(issue, prompt_template) if turn == 1 else self._continuation_prompt(turn)
            cmd = f"{self.command} <<'__PROMPT__'\n{prompt}\n__PROMPT__"

            proc = await asyncio.create_subprocess_shell(
                cmd,
                cwd=workspace,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
            stdout, _ = await proc.communicate()
            last_rc = int(proc.returncode or 0)

            if last_rc != 0:
                raise RuntimeError(f"agent command failed (turn {turn}): rc={last_rc} output={stdout.decode(errors='ignore')[:500]}")

            # assume single turn success by default; orchestration can schedule continuation if needed
            break

        return {
            "turns": turn,
            "returncode": last_rc,
            "seconds": round(time.time() - started, 2),
        }

    def _continuation_prompt(self, turn: int) -> str:
        return f"Continuation turn {turn}: continue remaining ticket work from current workspace state."
