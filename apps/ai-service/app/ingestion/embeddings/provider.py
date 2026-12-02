import math
from typing import Protocol

from langchain_openai import OpenAIEmbeddings

from app.core.config import get_settings


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...


class OpenAIEmbeddingProvider:
    def __init__(self, client: EmbeddingProvider | None = None) -> None:
        settings = get_settings()
        if client is None:
            if not settings.openai_api_key:
                raise RuntimeError("OPENAI_API_KEY must be configured to process ingestion jobs.")
            client = OpenAIEmbeddings(
                model=settings.embedding_model,
                dimensions=settings.embedding_dimensions,
                api_key=settings.openai_api_key,
                max_retries=0,
            )
        self._client = client

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = self._client.embed_documents(texts)
        expected_dimensions = get_settings().embedding_dimensions
        if len(vectors) != len(texts):
            raise ValueError("Embedding provider returned an unexpected number of vectors.")
        for vector in vectors:
            if len(vector) != expected_dimensions or not all(
                math.isfinite(value) for value in vector
            ):
                raise ValueError(
                    "Embedding provider returned a vector with invalid dimensions or values."
                )
        return vectors
