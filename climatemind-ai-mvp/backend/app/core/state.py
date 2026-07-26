"""
Shared state object that flows through the LangGraph orchestration graph.

This is the single source of truth for a query's lifecycle: every agent reads
from it and writes back to it. Nothing is passed agent-to-agent out of band —
that's what keeps the audit trail complete and the graph debuggable.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any, TypedDict
import operator


class EvidenceSource(str, Enum):
    STRUCTURED_DB = "structured_db"       # emission factor tables, etc.
    VECTOR_RETRIEVAL = "vector_retrieval"  # semantic search over documents
    LITERATURE_API = "literature_api"      # Semantic Scholar / arXiv / etc.
    CALCULATION = "calculation"            # derived by a deterministic formula


class EvidenceItem(TypedDict):
    id: str
    claim: str
    source: EvidenceSource
    citation: str          # human-readable reference (title, URL, or table name)
    confidence: float      # 0.0-1.0, set by the producing agent
    produced_by: str       # agent name


class AgentOutput(TypedDict):
    agent_name: str
    summary: str
    evidence: list[EvidenceItem]
    confidence: float
    warnings: list[str]


class VerificationResult(TypedDict):
    passed: bool
    aggregate_confidence: float
    unsupported_claims: list[str]
    notes: list[str]


class AuditEvent(TypedDict):
    timestamp: str
    node: str
    detail: str


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_audit_event(node: str, detail: str) -> AuditEvent:
    return {"timestamp": _now(), "node": node, "detail": detail}


class ClimateMindState(TypedDict):
    session_id: str
    user_query: str
    context: dict[str, Any]  # structured inputs, e.g. carbon line_items

    # Populated by the Planner node
    required_agents: list[str]

    # Each agent writes its own key; reducers append rather than overwrite so
    # parallel branches (e.g. research + carbon running concurrently) don't
    # clobber each other.
    agent_outputs: Annotated[dict[str, AgentOutput], operator.or_]
    evidence_pool: Annotated[list[EvidenceItem], operator.add]
    audit_trail: Annotated[list[AuditEvent], operator.add]

    verification: VerificationResult | None
    final_answer: str | None
