import math
from typing import Protocol

from langchain_openai import OpenAIEmbeddings

from app.core.config import get_settings


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class EmbeddingUnavailable(RuntimeError):
    """The configured embedding provider is temporarily unavailable."""


class OpenAIEmbeddingProvider:
    def __init__(self, client: EmbeddingProvider | None = None) -> None:
        settings = get_settings()
        if client is None:
            if not settings.openai_api_key:
                raise EmbeddingUnavailable("OPENAI_API_KEY is not configured.")
            client = OpenAIEmbeddings(
                model=settings.embedding_model,
                dimensions=settings.embedding_dimensions,
                api_key=settings.openai_api_key,
                request_timeout=settings.embedding_timeout_seconds,
                max_retries=2,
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

    def embed_query(self, text: str) -> list[float]:
        try:
            vector = self._client.embed_query(text)
        except Exception as error:
            from openai import APIError

            if isinstance(error, APIError):
                raise EmbeddingUnavailable("Embedding provider is unavailable.") from error
            raise
        if len(vector) != get_settings().embedding_dimensions or not all(
            math.isfinite(value) for value in vector
        ):
            raise ValueError(
                "Embedding provider returned a vector with invalid dimensions or values."
            )
        return vector
