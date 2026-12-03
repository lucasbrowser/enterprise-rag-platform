from typing import Any

from app.search.models import SearchResult


class SearchResultMapper:
    @staticmethod
    def map_row(row: dict[str, Any]) -> SearchResult:
        return SearchResult(
            chunk_id=row["chunk_id"],
            document_id=row["document_id"],
            document_version_id=f"{row['document_id']}:{row['version_number']}",
            document_name=row["document_name"],
            page_number=row["page_number"],
            chunk_index=row["chunk_index"],
            content=row["content"],
            similarity_score=float(row["similarity_score"]),
        )
