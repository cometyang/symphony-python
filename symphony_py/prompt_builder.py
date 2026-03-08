from __future__ import annotations

from .models import Issue


def build_prompt(issue: Issue, template: str) -> str:
    # Minimal templating to keep dependencies tiny.
    out = template
    out = out.replace("{{ issue.identifier }}", issue.identifier)
    out = out.replace("{{ issue.title }}", issue.title)
    out = out.replace("{{ issue.description }}", issue.description or "")
    return out
