import re

from app.rag.models import ContextSource, GenerationPayload, RagCitation

_REFERENCE_PATTERN = re.compile(r"\[(S\d+)\]")


class CitationValidator:
    def validate(
        self, payload: GenerationPayload, sources: list[ContextSource]
    ) -> list[RagCitation] | None:
        source_by_id = {source.source_id: source.result for source in sources}
        inline_ids = _REFERENCE_PATTERN.findall(payload.answer)
        declared_ids = payload.cited_source_ids
        if len(declared_ids) != len(set(declared_ids)):
            return None
        if set(inline_ids) != set(declared_ids):
            return None
        if any(source_id not in source_by_id for source_id in declared_ids):
            return None

        citations: list[RagCitation] = []
        for source_id in dict.fromkeys(inline_ids):
            result = source_by_id[source_id]
            citations.append(
                RagCitation(
                    source_id=source_id,
                    chunk_id=result.chunk_id,
                    document_id=result.document_id,
                    document_version_id=result.document_version_id,
                    document_name=result.document_name,
                    page_number=result.page_number,
                    chunk_index=result.chunk_index,
                    similarity_score=result.similarity_score,
                )
            )
        return citations
