"""
Literature retrieval client.

Default backend is the Semantic Scholar Graph API (free, no key required for
low-volume use — an API key raises the rate limit). This is a real,
network-calling client, not a stub. An OfflineRetrievalClient is provided
alongside it purely for unit tests and for demoing without network access;
it is never the default and is never used outside tests.

Swap backends by injecting a different client into ResearchAgent — nothing
in the agent layer depends on which one is active.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx

SEMANTIC_SCHOLAR_SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"


@dataclass(frozen=True)
class LiteratureResult:
    title: str
    authors: list[str]
    year: int | None
    venue: str | None
    abstract: str | None
    url: str
    citation_count: int


class RetrievalClient(ABC):
    @abstractmethod
    async def search(self, query: str, limit: int = 5) -> list[LiteratureResult]:
        ...


class SemanticScholarClient(RetrievalClient):
    def __init__(self, api_key: str | None = None, timeout: float = 15.0):
        self._api_key = api_key
        self._timeout = timeout

    async def search(self, query: str, limit: int = 5) -> list[LiteratureResult]:
        headers = {"x-api-key": self._api_key} if self._api_key else {}
        params = {
            "query": query,
            "limit": limit,
            "fields": "title,authors,year,venue,abstract,url,citationCount",
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(
                SEMANTIC_SCHOLAR_SEARCH_URL, params=params, headers=headers
            )
            response.raise_for_status()
            payload = response.json()

        results: list[LiteratureResult] = []
        for entry in payload.get("data", []):
            results.append(
                LiteratureResult(
                    title=entry.get("title") or "Untitled",
                    authors=[a.get("name", "") for a in entry.get("authors", [])],
                    year=entry.get("year"),
                    venue=entry.get("venue"),
                    abstract=entry.get("abstract"),
                    url=entry.get("url") or "",
                    citation_count=entry.get("citationCount") or 0,
                )
            )
        return results


class OfflineRetrievalClient(RetrievalClient):
    """Fixture-backed client for tests and offline demos. Never used in production."""

    def __init__(self, fixture: list[LiteratureResult] | None = None):
        self._fixture = fixture or []

    async def search(self, query: str, limit: int = 5) -> list[LiteratureResult]:
        return self._fixture[:limit]
