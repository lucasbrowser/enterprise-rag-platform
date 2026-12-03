from uuid import UUID

from pgvector import Vector

from app.core.database import connect
from app.search.access_filter import DocumentAccessFilter
from app.search.models import SearchResult
from app.search.result_mapper import SearchResultMapper


class VectorSearchRepository:
    def search(
        self,
        tenant_id: UUID,
        vector: list[float],
        document_ids: list[UUID] | None,
        content_types: list[str] | None,
        top_k: int,
        threshold: float,
    ) -> list[SearchResult]:
        (
            tenant,
            scoped_document_ids,
            repeated_document_ids,
            scoped_content_types,
            repeated_content_types,
        ) = DocumentAccessFilter.parameters(tenant_id, document_ids, content_types)
        with connect() as connection, connection.transaction():
            connection.execute("SET LOCAL hnsw.iterative_scan = 'strict_order'")
            rows = connection.execute(
                """SELECT c.id AS chunk_id, c.document_id, c.version_number,
                          v.file_name AS document_name, c.page_number, c.chunk_index,
                          c.content, 1 - (c.embedding <=> %s) AS similarity_score
                     FROM document_chunks c
                     JOIN document_records d
                       ON d.id = c.document_id AND d.tenant_id = c.tenant_id
                     JOIN document_versions v
                       ON v.document_id = c.document_id AND v.tenant_id = c.tenant_id
                      AND v.version_number = c.version_number
                     JOIN ingestion_jobs j
                       ON j.tenant_id = c.tenant_id AND j.document_id = c.document_id
                      AND j.version_number = c.version_number
                      AND j.checksum_sha256 = c.checksum_sha256 AND j.status = 'COMPLETED'
                    WHERE c.tenant_id = %s AND d.deleted_at IS NULL
                      AND (%s::uuid[] IS NULL OR c.document_id = ANY(%s::uuid[]))
                      AND (%s::text[] IS NULL OR v.content_type = ANY(%s::text[]))
                      AND NOT EXISTS (
                          SELECT 1 FROM document_versions newer
                           WHERE newer.tenant_id = c.tenant_id
                             AND newer.document_id = c.document_id
                             AND newer.version_number > c.version_number
                      )
                      AND 1 - (c.embedding <=> %s) >= %s
                    ORDER BY c.embedding <=> %s
                    LIMIT %s""",
                (
                    Vector(vector),
                    tenant,
                    scoped_document_ids,
                    repeated_document_ids,
                    scoped_content_types,
                    repeated_content_types,
                    Vector(vector),
                    threshold,
                    Vector(vector),
                    top_k,
                ),
            ).fetchall()
        return [SearchResultMapper.map_row(dict(row)) for row in rows]
