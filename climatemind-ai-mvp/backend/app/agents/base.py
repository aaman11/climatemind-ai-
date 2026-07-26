"""
Agent base class and LLM client interface.

Every agent depends on LLMClient (an interface), never on a concrete
provider SDK. This is what makes "Gemini 2.5 Pro" a config value rather than
something wired into agent logic — swap GeminiClient for another
implementation and nothing above this layer changes.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.core.state import AgentOutput, EvidenceItem


class LLMClient(ABC):
    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        ...


class GeminiClient(LLMClient):
    """
    Thin wrapper around the Gemini API. Requires GEMINI_API_KEY. Not exercised
    in this sandbox (no outbound access to Google's API here) — this is the
    real implementation meant to run wherever GEMINI_API_KEY is configured.
    """

    def __init__(self, api_key: str, model: str = "gemini-2.5-pro"):
        self._api_key = api_key
        self._model = model

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        import google.generativeai as genai  # local import: optional dependency

        genai.configure(api_key=self._api_key)
        model = genai.GenerativeModel(self._model, system_instruction=system_prompt)
        response = await model.generate_content_async(user_prompt)
        return response.text


class Agent(ABC):
    name: str

    def __init__(self, llm: LLMClient):
        self._llm = llm

    @abstractmethod
    async def run(self, query: str, context: dict) -> AgentOutput:
        ...

    @staticmethod
    def make_output(
        agent_name: str,
        summary: str,
        evidence: list[EvidenceItem],
        confidence: float,
        warnings: list[str] | None = None,
    ) -> AgentOutput:
        return AgentOutput(
            agent_name=agent_name,
            summary=summary,
            evidence=evidence,
            confidence=confidence,
            warnings=warnings or [],
        )
