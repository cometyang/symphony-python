---
tracker:
  kind: memory
polling:
  interval_ms: 30000
workspace:
  root: /tmp/symphony_py_workspaces
agent:
  max_concurrent_agents: 3
  max_turns: 5
  max_retry_backoff_ms: 300000
codex:
  command: "echo 'implement issue'"
state:
  db_path: ./.symphony_py.db
server:
  host: 127.0.0.1
  port: 8081
hooks:
  timeout_ms: 60000
---

You are working on issue {{ issue.identifier }}.

Title: {{ issue.title }}
Description: {{ issue.description }}
