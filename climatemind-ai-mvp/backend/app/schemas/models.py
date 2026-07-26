from pydantic import BaseModel, Field


class LineItemIn(BaseModel):
    category_key: str = Field(..., description="See /api/v1/carbon/categories for valid keys")
    quantity: float = Field(..., gt=0)
    label: str | None = None


class QueryRequest(BaseModel):
    query: str
    line_items: list[LineItemIn] = Field(default_factory=list)
    result_limit: int = Field(default=5, ge=1, le=20)


class EvidenceOut(BaseModel):
    claim: str
    source: str
    citation: str
    confidence: float
    produced_by: str


class AgentOutputOut(BaseModel):
    agent_name: str
    summary: str
    confidence: float
    warnings: list[str]
    evidence: list[EvidenceOut]


class VerificationOut(BaseModel):
    passed: bool
    aggregate_confidence: float
    unsupported_claims: list[str]
    notes: list[str]


class QueryResponse(BaseModel):
    session_id: str
    final_answer: str
    verification: VerificationOut
    agent_outputs: dict[str, AgentOutputOut]
