from fastapi import FastAPI

app = FastAPI(title="Enterprise RAG AI Service", version="0.1.0")


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    """Expose a process liveness check without disclosing dependency details."""
    return {"status": "ok"}
