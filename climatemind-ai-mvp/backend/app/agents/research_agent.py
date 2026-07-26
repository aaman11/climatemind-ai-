"""
Research Agent.

Retrieves literature first, synthesizes second — the LLM is only ever shown
the retrieved abstracts and instructed to summarize *those*, never asked to
answer from parametric knowledge. If retrieval returns nothing, the agent
says so rather than falling back to an ungrounded LLM answer.
"""
from __future__ import annotations

import uuid

from app.agents.base import Agent
from app.core.state import AgentOutput, EvidenceItem, EvidenceSource
from app.domain.research.retrieval import RetrievalClient

SYNTHESIS_SYSTEM_PROMPT = """You are the Research Agent inside ClimateMind AI.
You will be given a user question and a list of retrieved paper abstracts.
Summarize ONLY what the retrieved abstracts support. Do not add outside
knowledge. If the abstracts don't answer the question, say so explicitly.
Every claim you make must be traceable to one of the numbered sources."""


class ResearchAgent(Agent):
    name = "research"

    def __init__(self, llm, retrieval_client: RetrievalClient):
        super().__init__(llm)
        self._retrieval = retrieval_client

    async def run(self, query: str, context: dict) -> AgentOutput:
        limit = context.get("limit", 5)
        results = await self._retrieval.search(query, limit=limit)

        if not results:
            return self.make_output(
                agent_name=self.name,
                summary="No literature results were found for this query.",
                evidence=[],
                confidence=0.0,
                warnings=["no_results"],
            )

        evidence: list[EvidenceItem] = [
            EvidenceItem(
                id=str(uuid.uuid4()),
                claim=r.title,
                source=EvidenceSource.LITERATURE_API,
                citation=f"{r.title} ({r.year}) — {r.url}" if r.url else r.title,
                confidence=min(0.5 + (r.citation_count / 1000), 0.95),
                produced_by=self.name,
            )
            for r in results
        ]

        numbered_sources = "\n".join(
            f"[{i+1}] {r.title} ({r.year}). {r.abstract or 'No abstract available.'}"
            for i, r in enumerate(results)
        )
        user_prompt = f"Question: {query}\n\nRetrieved sources:\n{numbered_sources}"
        summary = await self._llm.generate(SYNTHESIS_SYSTEM_PROMPT, user_prompt)

        avg_confidence = sum(e["confidence"] for e in evidence) / len(evidence)

        return self.make_output(
            agent_name=self.name,
            summary=summary,
            evidence=evidence,
            confidence=round(avg_confidence, 3),
        )
