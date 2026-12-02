from langchain_core.documents import Document

from app.core.config import Settings
from app.ingestion.extractors.normalizer import normalize_text
from app.ingestion.splitters import chunker


def test_normalizer_collapses_spacing_without_joining_paragraphs() -> None:
    assert normalize_text("  First   line  \r\n\r\n\n Second\tline ") == "First line\n\nSecond line"


def test_chunker_obeys_token_limits_and_preserves_page(monkeypatch) -> None:
    monkeypatch.setattr(
        chunker, "get_settings", lambda: Settings(chunk_size_tokens=24, chunk_overlap_tokens=4)
    )
    monkeypatch.setattr(chunker, "token_count", lambda text: len(text.split()))
    page = Document(
        page_content=("enterprise retrieval platform " * 120).strip(), metadata={"page_number": 3}
    )

    chunks = chunker.split_documents([page])

    assert len(chunks) > 1
    assert all(chunker.token_count(chunk.page_content) <= 24 for chunk in chunks)
    assert all(chunk.metadata["page_number"] == 3 for chunk in chunks)
    assert all(isinstance(chunk.metadata.get("start_index"), int) for chunk in chunks)
