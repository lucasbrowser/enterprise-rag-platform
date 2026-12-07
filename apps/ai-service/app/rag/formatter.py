from uuid import UUID

from app.rag.models import RagMetrics, RagResponse, RagStatus


class ResponseFormatter:
    @staticmethod
    def format(
        execution_id: UUID,
        answer: str,
        status: RagStatus,
        metrics: RagMetrics,
        citations=None,
    ) -> RagResponse:
        metrics.final_status = status
        return RagResponse(
            execution_id=execution_id,
            answer=answer,
            status=status,
            citations=citations or [],
            metrics=metrics,
        )
