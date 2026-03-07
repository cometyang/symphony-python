from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field

from .agent_runner import AgentRunner
from .config import Config
from .models import Issue, RunEntry
from .persistence import StateStore
from .tracker import LinearTracker, MemoryTracker, Tracker
from .workspace import WorkspaceManager


@dataclass
class RuntimeState:
    running: dict[str, asyncio.Task] = field(default_factory=dict)
    completed: set[str] = field(default_factory=set)
    retry_attempts: dict[str, int] = field(default_factory=dict)
    retry_schedule: dict[str, float] = field(default_factory=dict)


class Orchestrator:
    def __init__(self, config: Config, prompt_template: str) -> None:
        self.config = config
        self.prompt_template = prompt_template
        self.log = logging.getLogger("symphony_py.orchestrator")
        self.state = RuntimeState()
        self.workspace = WorkspaceManager(config.workspace_root)
        self.tracker = self._make_tracker()
        self.runner = AgentRunner(config.codex_command, config.max_turns)
        self.store = StateStore(config.state_db_path)

    def _make_tracker(self) -> Tracker:
        if self.config.tracker_kind == "memory":
            return MemoryTracker()
        if not self.config.tracker_api_key:
            raise RuntimeError("LINEAR_API_KEY/tracker.api_key required for linear tracker")
        return LinearTracker(self.config.tracker_endpoint, self.config.tracker_api_key, self.config.tracker_project_slug, self.config.active_states)

    async def run_forever(self) -> None:
        self.log.info("starting orchestrator")
        await self.store.init()
        while True:
            await self._tick()
            await asyncio.sleep(self.config.poll_interval_ms / 1000.0)

    async def _tick(self) -> None:
        queued_ids = await self.store.drain_webhook_issue_identifiers()
        queued_issues: list[Issue] = []
        for identifier in queued_ids:
            try:
                issue = await self.tracker.fetch_issue_by_identifier(identifier)
                if issue:
                    queued_issues.append(issue)
            except Exception as e:  # noqa: BLE001
                self.log.warning("webhook issue fetch failed for %s: %s", identifier, e)

        issues = await self.tracker.fetch_candidate_issues()
        issues = queued_issues + issues
        # de-duplicate by id and sort by priority
        uniq: dict[str, Issue] = {i.id: i for i in issues}
        issues = sorted(uniq.values(), key=lambda i: (i.priority if i.priority is not None else 9999, i.identifier))

        self._drain_finished_tasks()
        slots = max(0, self.config.max_concurrent_agents - len(self.state.running))
        if slots <= 0:
            return

        now = time.time()
        for issue in issues:
            if slots <= 0:
                break
            if issue.id in self.state.running:
                continue
            if issue.id in self.state.completed:
                continue
            if issue.id in self.state.retry_schedule and self.state.retry_schedule[issue.id] > now:
                continue

            task = asyncio.create_task(self._run_issue(issue))
            self.state.running[issue.id] = task
            slots -= 1

    async def _run_issue(self, issue: Issue) -> RunEntry:
        workspace, _created = self.workspace.ensure(issue.identifier)
        attempt = self.state.retry_attempts.get(issue.id, 0)
        entry = RunEntry(issue_id=issue.id, identifier=issue.identifier, attempt=attempt, workspace=str(workspace))
        try:
            result = await self.runner.run(issue, str(workspace), self.prompt_template)
            entry.status = "done"
            entry.meta = result
            self.state.completed.add(issue.id)
            self.log.info("issue completed: %s (%s)", issue.identifier, result)
        except Exception as e:  # noqa: BLE001
            entry.status = "failed"
            entry.error = str(e)
            attempt = self.state.retry_attempts.get(issue.id, 0) + 1
            self.state.retry_attempts[issue.id] = attempt
            delay_s = min((2 ** attempt) * 10, self.config.max_retry_backoff_ms / 1000)
            self.state.retry_schedule[issue.id] = time.time() + delay_s
            self.log.warning("issue failed: %s attempt=%s retry_in=%ss err=%s", issue.identifier, attempt, int(delay_s), e)
        finally:
            await self.store.record_run(
                issue_id=entry.issue_id,
                identifier=entry.identifier,
                status=entry.status,
                attempt=entry.attempt,
                workspace=entry.workspace,
                error=entry.error,
                meta=entry.meta,
            )
            self.state.running.pop(issue.id, None)
        return entry

    def _drain_finished_tasks(self) -> None:
        for issue_id, task in list(self.state.running.items()):
            if task.done():
                self.state.running.pop(issue_id, None)

    def snapshot(self) -> dict:
        return {
            "running": list(self.state.running.keys()),
            "completed": sorted(self.state.completed),
            "retry_attempts": dict(self.state.retry_attempts),
        }
