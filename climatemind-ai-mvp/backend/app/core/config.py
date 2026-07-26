"""
Application configuration.

All settings are environment-driven so nothing here differs between local dev,
staging, and Cloud Run. See .env.example for the full list of variables.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- App ---
    app_name: str = "ClimateMind AI"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    # --- LLM provider ---
    # Gemini is the target production model per the platform spec. The agent
    # layer talks to an LLMClient *interface* (see agents/base.py), so swapping
    # providers never touches agent logic.
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-pro"

    # --- Research retrieval ---
    semantic_scholar_api_key: str | None = None  # optional, raises rate limits

    # --- Database ---
    database_url: str = "postgresql+asyncpg://climatemind:climatemind@localhost:5432/climatemind"

    # --- Confidence thresholds (Verification Agent) ---
    min_acceptable_confidence: float = 0.55
    min_citation_count_for_high_confidence: int = 2


@lru_cache
def get_settings() -> Settings:
    return Settings()
