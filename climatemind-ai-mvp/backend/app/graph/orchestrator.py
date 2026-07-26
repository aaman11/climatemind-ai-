"""
LangGraph orchestration graph.

Graph shape:

    START -> planner -> {research?, carbon_intelligence?} -> verification -> writer -> END

The Planner node decides which of the available agents `required_agents`
contains; the graph then fans out into only those branches (LangGraph's
conditional edges), and both branches converge on `verification` before
`writer` is allowed to run. This is what enforces "no agent output reaches
the user without passing verification" as a structural graph property rather
than a coding convention some future PR could accidentally skip.

Planner is intentionally a simple keyword classifier for this MVP scope —
swapping it for an LLM-based intent classifier is a contained change to
`_plan()` only.
"""
from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agents.base import LLMClient
from app.agents.carbon_agent import CarbonIntelligenceAgent
from app.agents.research_agent import ResearchAgent
from app.agents.verification_agent import VerificationAgent
from app.core.config import Settings
from app.core.state import ClimateMindState, make_audit_event
from app.domain.research.retrieval import RetrievalClient

CARBON_KEYWORDS = ("emission", "co2", "carbon", "footprint", "scope 1", "scope 2", "scope 3")


def _plan(state: ClimateMindState) -> dict:
    query_lower = state["user_query"].lower()
    required = []
    if any(kw in query_lower for kw in CARBON_KEYWORDS) or "line_items" in state.get("context", {}):
        required.append("carbon_intelligence")
    # Research runs by default — grounding is cheap and almost always useful.
    required.append("research")

    return {
        "required_agents": required,
        "audit_trail": [make_audit_event("planner", f"required_agents={required}")],
    }


def _route_after_plan(state: ClimateMindState) -> list[str]:
    return [a for a in state["required_agents"] if a in ("research", "carbon_intelligence")]


def build_graph(
    llm: LLMClient,
    retrieval_client: RetrievalClient,
    settings: Settings,
):
    research_agent = ResearchAgent(llm, retrieval_client)
    carbon_agent = CarbonIntelligenceAgent(llm)
    verification_agent = VerificationAgent(settings)

    async def research_node(state: ClimateMindState) -> dict:
        output = await research_agent.run(state["user_query"], state.get("context", {}))
        return {
            "agent_outputs": {research_agent.name: output},
            "evidence_pool": output["evidence"],
            "audit_trail": [make_audit_event("research", f"confidence={output['confidence']}")],
        }

    async def carbon_node(state: ClimateMindState) -> dict:
        output = await carbon_agent.run(state["user_query"], state.get("context", {}))
        return {
            "agent_outputs": {carbon_agent.name: output},
            "evidence_pool": output["evidence"],
            "audit_trail": [make_audit_event("carbon_intelligence", f"confidence={output['confidence']}")],
        }

    def verification_node(state: ClimateMindState) -> dict:
        result = verification_agent.run(state["agent_outputs"])
        return {
            "verification": result,
            "audit_trail": [make_audit_event("verification", f"passed={result['passed']}")],
        }

    def writer_node(state: ClimateMindState) -> dict:
        verification = state["verification"]
        if verification is None or not verification["passed"]:
            answer = (
                "I can't give you a confident answer to this yet.\n"
                f"Reasons: {'; '.join(verification['unsupported_claims'] + verification['notes']) if verification else 'no verification result'}"
            )
        else:
            sections = [
                f"[{name}]\n{output['summary']}"
                for name, output in state["agent_outputs"].items()
            ]
            answer = "\n\n".join(sections)
            if verification["notes"]:
                answer += "\n\n[Notes]\n" + "\n".join(verification["notes"])

        return {
            "final_answer": answer,
            "audit_trail": [make_audit_event("writer", "final_answer composed")],
        }

    graph = StateGraph(ClimateMindState)
    graph.add_node("planner", _plan)
    graph.add_node("research", research_node)
    graph.add_node("carbon_intelligence", carbon_node)
    graph.add_node("verification", verification_node)
    graph.add_node("writer", writer_node)

    graph.set_entry_point("planner")
    graph.add_conditional_edges("planner", _route_after_plan, {
        "research": "research",
        "carbon_intelligence": "carbon_intelligence",
    })
    graph.add_edge("research", "verification")
    graph.add_edge("carbon_intelligence", "verification")
    graph.add_edge("verification", "writer")
    graph.add_edge("writer", END)

    return graph.compile()
