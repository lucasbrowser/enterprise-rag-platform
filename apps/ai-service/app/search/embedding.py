import math

from app.core.config import get_settings
from app.ingestion.embeddings.provider import EmbeddingProvider, OpenAIEmbeddingProvider


class QueryEmbeddingService:
    def __init__(self, provider: EmbeddingProvider | None = None) -> None:
        self._provider = provider or OpenAIEmbeddingProvider()

    def embed(self, query: str) -> list[float]:
        vector = self._provider.embed_query(query)
        if len(vector) != get_settings().embedding_dimensions or not all(
            math.isfinite(value) for value in vector
        ):
            raise ValueError("Query embedding has invalid dimensions or values.")
        return vector
