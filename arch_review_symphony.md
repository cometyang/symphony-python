# Architecture Review: openai/symphony

## Summary
`symphony` is an orchestrator for issue-driven coding-agent execution. Its architecture is strong in **separation of concerns**, **fault tolerance**, and **operational observability**. The Elixir implementation maps closely to the spec and uses OTP/GenServer supervision patterns appropriately for a long-running scheduler.

## High-level architecture
- `Workflow Loader` (`WORKFLOW.md` front matter + prompt body)
- `Config` typed runtime view with defaults + env indirection
- `Tracker` adapter abstraction (`Linear` + `Memory`)
- `Orchestrator` poll loop, concurrency gate, retries, reconciliation
- `Workspace` per-issue isolation + lifecycle hooks
- `AgentRunner` turn-based Codex app-server sessions
- `Observability` logs + dashboard/pubsub/http endpoints

## What is done well
1. **Policy/config decoupling**
   - Workflow policy stays in-repo (`WORKFLOW.md`) while orchestrator logic remains generic.
2. **Strong runtime loop design**
   - bounded concurrency, retry with backoff, and restart-friendly behavior.
3. **Adapter boundary for tracker**
   - tracker abstraction enables multi-backend evolution.
4. **Workspace safety checks**
   - explicit path-root checks and symlink escape protection reduce file-system risk.
5. **Operational signals**
   - structured logs and status surface make multi-agent debugging practical.

## Risks / limitations
1. **Single-node in-memory state**
   - easy operations, but limited HA and horizontal scaling.
2. **Tracker polling model**
   - simple and robust but eventually-consistent; can increase API load.
3. **Trust posture variance**
   - spec intentionally allows broad trust levels; production hardening is implementation-dependent.
4. **Prompt-templating contract drift**
   - if workflow template semantics evolve, runtime assumptions may diverge without schema versioning.

## Recommendations
1. Add explicit **workflow schema versioning** and migration checks.
2. Add optional **durable state backend** (SQLite/Postgres) for audit + crash consistency.
3. Add **event-driven tracker mode** (webhook ingestion) to complement polling.
4. Add **fine-grained safety policy profiles** (strict/standard/trusted) with explicit guardrails.
5. Add **idempotency keys** and stronger reconciliation semantics for retry edge cases.

## Python rewrite scope
A practical Python rewrite should preserve these invariants:
- isolated per-issue workspace
- bounded concurrency dispatch
- deterministic retries with capped exponential backoff
- tracker adapter interface
- workflow-driven prompt/config contract

This repo now includes a Python scaffold implementing those core invariants under `symphony-python/symphony_py/`.
