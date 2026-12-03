from uuid import UUID


class DocumentAccessFilter:
    """Builds filters from the trusted Java tenant context and optional document scope."""

    @staticmethod
    def parameters(
        tenant_id: UUID, document_ids: list[UUID] | None, content_types: list[str] | None
    ) -> tuple:
        if not tenant_id:
            raise ValueError("A trusted tenant context is required for semantic search.")
        return tenant_id, document_ids, document_ids, content_types, content_types
