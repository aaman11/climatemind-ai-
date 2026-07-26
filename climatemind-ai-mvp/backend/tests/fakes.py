from app.agents.base import LLMClient


class FakeLLMClient(LLMClient):
    """Deterministic stand-in for Gemini — used only in tests."""

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        return f"[fake synthesis based on {user_prompt.count('[')} sources]"
