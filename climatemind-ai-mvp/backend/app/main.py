from fastapi import FastAPI

from app.api.routes import query
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Autonomous multi-agent climate intelligence platform.",
    version="0.1.0",
)

app.include_router(query.router, prefix=settings.api_v1_prefix)


@app.get("/health")
async def health():
    return {"status": "ok", "environment": settings.environment}
