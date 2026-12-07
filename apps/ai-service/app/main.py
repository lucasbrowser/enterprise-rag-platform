from fastapi import FastAPI

from app.api.ingestion import router as ingestion_router
from app.api.rag import router as rag_router
from app.api.search import router as search_router
from app.core.logging import configure_logging

configure_logging()
app = FastAPI(title="Enterprise RAG AI Service", version="0.1.0")
app.include_router(ingestion_router)
app.include_router(search_router)
app.include_router(rag_router)


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    """Expose a process liveness check without disclosing dependency details."""
    return {"status": "ok"}
