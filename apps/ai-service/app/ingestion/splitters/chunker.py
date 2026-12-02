from functools import lru_cache

import tiktoken
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import get_settings


@lru_cache(maxsize=1)
def _encoding() -> tiktoken.Encoding:
    return tiktoken.get_encoding("cl100k_base")


def token_count(text: str) -> int:
    return len(_encoding().encode(text))


def split_documents(documents: list[Document]) -> list[Document]:
    settings = get_settings()
    if (
        settings.chunk_size_tokens < 1
        or not 0 <= settings.chunk_overlap_tokens < settings.chunk_size_tokens
    ):
        raise ValueError("Chunk size must be positive and overlap smaller than chunk size.")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size_tokens,
        chunk_overlap=settings.chunk_overlap_tokens,
        length_function=token_count,
        add_start_index=True,
    )
    chunks: list[Document] = []
    for page_document in documents:
        chunks.extend(splitter.split_documents([page_document]))
    if not chunks:
        raise ValueError("Document produced no chunks.")
    return chunks
