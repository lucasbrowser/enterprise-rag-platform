import pytest

from app.core.config import Settings
from app.ingestion.embeddings import provider as embeddings


class FakeProvider:
    def __init__(self, vectors: list[list[float]]) -> None:
        self.vectors = vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.vectors


def test_embedding_provider_accepts_expected_dimensions(monkeypatch) -> None:
    monkeypatch.setattr(embeddings, "get_settings", lambda: Settings())
    provider = embeddings.OpenAIEmbeddingProvider(FakeProvider([[0.0] * 1536]))

    assert len(provider.embed_documents(["safe test content"])[0]) == 1536


def test_embedding_provider_rejects_wrong_dimension(monkeypatch) -> None:
    monkeypatch.setattr(embeddings, "get_settings", lambda: Settings())
    provider = embeddings.OpenAIEmbeddingProvider(FakeProvider([[0.0, 1.0]]))

    with pytest.raises(ValueError, match="invalid dimensions"):
        provider.embed_documents(["safe test content"])


def test_embedding_provider_uses_bounded_request_timeout(monkeypatch) -> None:
    captured = {}

    class FakeOpenAIEmbeddings:
        def __init__(self, **kwargs) -> None:
            captured.update(kwargs)

    monkeypatch.setattr(
        embeddings,
        "get_settings",
        lambda: Settings(openai_api_key="test-key", embedding_timeout_seconds=8),
    )
    monkeypatch.setattr(embeddings, "OpenAIEmbeddings", FakeOpenAIEmbeddings)

    embeddings.OpenAIEmbeddingProvider()

    assert captured["request_timeout"] == 8
    assert captured["max_retries"] == 2
