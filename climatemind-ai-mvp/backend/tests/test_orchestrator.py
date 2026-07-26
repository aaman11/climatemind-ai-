import pytest

from app.core.config import Settings
from app.domain.research.retrieval import LiteratureResult, OfflineRetrievalClient
from app.graph.orchestrator import build_graph
from tests.fakes import FakeLLMClient


@pytest.mark.asyncio
async def test_carbon_query_end_to_end():
    settings = Settings(min_acceptable_confidence=0.5)
    retrieval = OfflineRetrievalClient(fixture=[
        LiteratureResult(
            title="Corporate Scope 3 emissions accounting: a review",
            authors=["A. Researcher"], year=2023, venue="Nature Climate",
            abstract="A review of Scope 3 accounting methods.",
            url="https://example.org/paper1", citation_count=42,
        )
    ])
    app = build_graph(FakeLLMClient(), retrieval, settings)

    result = await app.ainvoke({
        "session_id": "test-session",
        "user_query": "What is our carbon footprint from air travel and electricity?",
        "context": {
            "line_items": [
                {"category_key": "electricity_grid_avg_apac", "quantity": 5000},
                {"category_key": "air_travel_long_haul", "quantity": 3000},
            ]
        },
        "required_agents": [],
        "agent_outputs": {},
        "evidence_pool": [],
        "audit_trail": [],
        "verification": None,
        "final_answer": None,
    })

    assert "carbon_intelligence" in result["agent_outputs"]
    assert "research" in result["agent_outputs"]
    assert result["verification"]["passed"] is True
    assert result["final_answer"] is not None
    assert "carbon_intelligence" in result["final_answer"]
    assert len(result["audit_trail"]) >= 5  # planner, both agents, verification, writer


@pytest.mark.asyncio
async def test_non_carbon_query_skips_carbon_agent():
    settings = Settings()
    retrieval = OfflineRetrievalClient(fixture=[])  # no results on purpose
    app = build_graph(FakeLLMClient(), retrieval, settings)

    result = await app.ainvoke({
        "session_id": "test-session-2",
        "user_query": "Summarize recent research on urban heat islands.",
        "context": {},
        "required_agents": [],
        "agent_outputs": {},
        "evidence_pool": [],
        "audit_trail": [],
        "verification": None,
        "final_answer": None,
    })

    assert "carbon_intelligence" not in result["agent_outputs"]
    assert "research" in result["agent_outputs"]
    # no retrieval results -> low confidence -> verification should fail
    assert result["verification"]["passed"] is False
