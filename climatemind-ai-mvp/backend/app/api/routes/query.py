import uuid

from fastapi import APIRouter, Depends

from app.agents.base import GeminiClient, LLMClient
from app.core.config import Settings, get_settings
from app.domain.research.retrieval import RetrievalClient, SemanticScholarClient
from app.graph.orchestrator import build_graph
from app.schemas.models import QueryRequest, QueryResponse

router = APIRouter(prefix="/query", tags=["query"])


def get_llm_client(settings: Settings = Depends(get_settings)) -> LLMClient:
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Set it in your environment or .env file — "
            "see .env.example."
        )
    return GeminiClient(api_key=settings.gemini_api_key, model=settings.gemini_model)


def get_retrieval_client(settings: Settings = Depends(get_settings)) -> RetrievalClient:
    return SemanticScholarClient(api_key=settings.semantic_scholar_api_key)


@router.post("", response_model=QueryResponse)
async def run_query(
    request: QueryRequest,
    settings: Settings = Depends(get_settings),
    llm: LLMClient = Depends(get_llm_client),
    retrieval: RetrievalClient = Depends(get_retrieval_client),
) -> QueryResponse:
    graph = build_graph(llm, retrieval, settings)
    session_id = str(uuid.uuid4())

    result = await graph.ainvoke({
        "session_id": session_id,
        "user_query": request.query,
        "context": {
            "line_items": [item.model_dump() for item in request.line_items],
            "limit": request.result_limit,
        },
        "required_agents": [],
        "agent_outputs": {},
        "evidence_pool": [],
        "audit_trail": [],
        "verification": None,
        "final_answer": None,
    })

    return QueryResponse(
        session_id=session_id,
        final_answer=result["final_answer"],
        verification=result["verification"],
        agent_outputs=result["agent_outputs"],
    )
