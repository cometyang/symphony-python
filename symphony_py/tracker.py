from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any
import httpx

from .models import Issue


class Tracker(ABC):
    @abstractmethod
    async def fetch_candidate_issues(self) -> list[Issue]: ...

    @abstractmethod
    async def fetch_issue_states_by_ids(self, issue_ids: list[str]) -> list[Issue]: ...

    @abstractmethod
    async def fetch_issue_by_identifier(self, identifier: str) -> Issue | None: ...


class MemoryTracker(Tracker):
    def __init__(self) -> None:
        self._issues = [
            Issue(id="1", identifier="MEM-1", title="Example task", description="Implement sample", state="Todo", priority=1)
        ]

    async def fetch_candidate_issues(self) -> list[Issue]:
        return list(self._issues)

    async def fetch_issue_states_by_ids(self, issue_ids: list[str]) -> list[Issue]:
        return [i for i in self._issues if i.id in issue_ids]

    async def fetch_issue_by_identifier(self, identifier: str) -> Issue | None:
        key = identifier.strip().upper()
        for i in self._issues:
            if i.identifier.upper() == key:
                return i
        return None


class LinearTracker(Tracker):
    def __init__(self, endpoint: str, api_key: str, project_slug: str | None, active_states: list[str]) -> None:
        self.endpoint = endpoint
        self.api_key = api_key
        self.project_slug = project_slug
        self.active_states = active_states

    async def fetch_candidate_issues(self) -> list[Issue]:
        query = """
        query($states:[String!], $projectSlug:String){
          issues(filter:{state:{name:{in:$states}}, project:{slug:{eq:$projectSlug}}}, first:50){
            nodes{id identifier title description priority url state{name}}
          }
        }
        """
        payload = {"query": query, "variables": {"states": self.active_states, "projectSlug": self.project_slug}}
        data = await self._graphql(payload)
        nodes = (((data.get("data") or {}).get("issues") or {}).get("nodes") or [])
        return [
            Issue(
                id=n["id"],
                identifier=n["identifier"],
                title=n.get("title", ""),
                description=n.get("description"),
                state=((n.get("state") or {}).get("name") or ""),
                priority=n.get("priority"),
                url=n.get("url"),
            )
            for n in nodes
        ]

    async def fetch_issue_states_by_ids(self, issue_ids: list[str]) -> list[Issue]:
        query = """
        query($ids:[String!]){ issues(filter:{id:{in:$ids}}, first:50){nodes{id identifier title description state{name} priority url}} }
        """
        data = await self._graphql({"query": query, "variables": {"ids": issue_ids}})
        nodes = (((data.get("data") or {}).get("issues") or {}).get("nodes") or [])
        return [
            Issue(id=n["id"], identifier=n["identifier"], title=n.get("title", ""), description=n.get("description"), state=((n.get("state") or {}).get("name") or ""), priority=n.get("priority"), url=n.get("url"))
            for n in nodes
        ]

    async def fetch_issue_by_identifier(self, identifier: str) -> Issue | None:
        query = """
        query($identifier:String!){ issue(identifier:$identifier){id identifier title description priority url state{name}} }
        """
        data = await self._graphql({"query": query, "variables": {"identifier": identifier}})
        n = (data.get("data") or {}).get("issue")
        if not n:
            return None
        return Issue(
            id=n["id"],
            identifier=n["identifier"],
            title=n.get("title", ""),
            description=n.get("description"),
            state=((n.get("state") or {}).get("name") or ""),
            priority=n.get("priority"),
            url=n.get("url"),
        )

    async def _graphql(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": self.api_key, "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(self.endpoint, headers=headers, json=payload)
            r.raise_for_status()
            out = r.json()
        if out.get("errors"):
            raise RuntimeError(f"Linear GraphQL error: {out['errors']}")
        return out
