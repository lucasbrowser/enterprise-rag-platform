from functools import lru_cache

import tiktoken

from app.rag.models import ContextSource
from app.search.models import SearchResult


class ContextBuilder:
    def __init__(self, max_tokens: int, token_counter=None) -> None:
        self.max_tokens = max_tokens
        self._token_counter = token_counter or self._count_tokens

    @staticmethod
    def _count_tokens(text: str) -> int:
        return len(_encoding().encode(text, disallowed_special=()))

    def build(self, results: list[SearchResult]) -> tuple[str, list[ContextSource]]:
        blocks: list[str] = []
        sources: list[ContextSource] = []
        seen_chunks: set[str] = set()
        used_tokens = 0

        for result in results:
            chunk_key = str(result.chunk_id)
            if chunk_key in seen_chunks:
                continue
            seen_chunks.add(chunk_key)

            source_id = f"S{len(sources) + 1}"
            metadata = [f"Referência: [{source_id}]"]
            if result.document_name:
                metadata.append(f"Documento: {result.document_name}")
            if result.document_version_id:
                metadata.append(f"Versão: {result.document_version_id}")
            if result.page_number is not None:
                metadata.append(f"Página: {result.page_number}")
            block = "\n".join([*metadata, "Conteúdo:", result.content])
            block_tokens = self._token_counter(block)
            if used_tokens + block_tokens > self.max_tokens:
                continue

            used_tokens += block_tokens
            blocks.append(block)
            sources.append(ContextSource(source_id=source_id, result=result, rendered=block))

        return "\n\n".join(blocks), sources


@lru_cache(maxsize=1)
def _encoding():
    return tiktoken.get_encoding("cl100k_base")
