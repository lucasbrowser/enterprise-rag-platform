import logging
import time
from uuid import uuid4

from app.core.config import get_settings
from app.rag.citations import CitationValidator
from app.rag.context import ContextBuilder
from app.rag.formatter import ResponseFormatter
from app.rag.models import RagMetrics, RagRequest, RagResponse, RagStatus
from app.rag.prompts import PromptManager
from app.rag.provider import GenerationResult, LangChainOpenAIProvider
from app.search.service import SemanticSearchService

logger = logging.getLogger(__name__)

_NO_RESULTS = "Não encontrei documentos processados que correspondam à pergunta."
_INSUFFICIENT = "As fontes recuperadas não fornecem evidências suficientes para responder."
_INVALID_CITATIONS = (
    "Não foi possível validar as referências da resposta. Tente reformular a pergunta."
)


class RagOrchestrator:
    def __init__(
        self,
        search_service: SemanticSearchService | None = None,
        context_builder: ContextBuilder | None = None,
        prompt_manager: PromptManager | None = None,
        provider_factory=None,
        citation_validator: CitationValidator | None = None,
    ) -> None:
        settings = get_settings()
        self._search = search_service or SemanticSearchService()
        self._context_builder = context_builder or ContextBuilder(settings.rag_max_context_tokens)
        self._prompts = prompt_manager or PromptManager()
        self._provider_factory = provider_factory or LangChainOpenAIProvider
        self._citation_validator = citation_validator or CitationValidator()

    def answer(self, request: RagRequest) -> RagResponse:
        started = time.perf_counter()
        execution_id = uuid4()
        retrieval = self._search.search(
            request.tenant_id,
            request.question,
            request.document_ids,
            request.content_types,
            request.top_k,
            request.threshold,
        )
        retrieval_ms = retrieval.elapsed_ms
        context_started = time.perf_counter()
        context, sources = self._context_builder.build(retrieval.results)
        context_build_ms = (time.perf_counter() - context_started) * 1000
        metrics = RagMetrics(
            retrieval_ms=retrieval_ms,
            context_build_ms=context_build_ms,
            total_ms=(time.perf_counter() - started) * 1000,
            retrieved_source_count=len(retrieval.results),
            used_source_count=len(sources),
            prompt_version=self._prompts.version,
        )

        if not retrieval.results:
            return ResponseFormatter.format(
                execution_id, _NO_RESULTS, RagStatus.NO_RESULTS, metrics
            )
        if not sources:
            return ResponseFormatter.format(
                execution_id, _INSUFFICIENT, RagStatus.INSUFFICIENT_EVIDENCE, metrics
            )

        generation_started = time.perf_counter()
        generated: GenerationResult = self._provider_factory().generate(
            self._prompts.system_prompt(),
            self._prompts.user_message(request.question, context),
        )
        generation_ms = (time.perf_counter() - generation_started) * 1000
        metrics.generation_ms = generation_ms
        metrics.total_ms = (time.perf_counter() - started) * 1000
        metrics.model = generated.model
        metrics.input_tokens = generated.input_tokens
        metrics.output_tokens = generated.output_tokens

        if generated.payload.status == "INSUFFICIENT_EVIDENCE":
            logger.info(
                "RAG execution completed",
                extra={
                    "rag_execution_id": str(execution_id),
                    "rag_status": RagStatus.INSUFFICIENT_EVIDENCE.value,
                    "retrieval_elapsed_ms": round(retrieval_ms, 2),
                    "context_build_elapsed_ms": round(context_build_ms, 2),
                    "generation_elapsed_ms": round(generation_ms, 2),
                    "total_elapsed_ms": round(metrics.total_ms, 2),
                    "retrieved_source_count": metrics.retrieved_source_count,
                    "used_source_count": metrics.used_source_count,
                    "cited_source_count": 0,
                    "llm_model": generated.model,
                    "input_tokens": generated.input_tokens,
                    "output_tokens": generated.output_tokens,
                },
            )
            return ResponseFormatter.format(
                execution_id, _INSUFFICIENT, RagStatus.INSUFFICIENT_EVIDENCE, metrics
            )

        citations = self._citation_validator.validate(generated.payload, sources)
        if citations is None or not citations:
            metrics.cited_source_count = 0
            logger.warning(
                "RAG citations failed validation",
                extra={
                    "rag_execution_id": str(execution_id),
                    "rag_status": RagStatus.PROCESSING_ERROR.value,
                },
            )
            return ResponseFormatter.format(
                execution_id, _INVALID_CITATIONS, RagStatus.PROCESSING_ERROR, metrics
            )

        metrics.cited_source_count = len(citations)
        logger.info(
            "RAG execution completed",
            extra={
                "rag_execution_id": str(execution_id),
                "rag_status": RagStatus.ANSWERED.value,
                "retrieval_elapsed_ms": round(retrieval_ms, 2),
                "context_build_elapsed_ms": round(context_build_ms, 2),
                "generation_elapsed_ms": round(generation_ms, 2),
                "total_elapsed_ms": round(metrics.total_ms, 2),
                "retrieved_source_count": metrics.retrieved_source_count,
                "used_source_count": metrics.used_source_count,
                "cited_source_count": metrics.cited_source_count,
                "llm_model": generated.model,
                "input_tokens": generated.input_tokens,
                "output_tokens": generated.output_tokens,
            },
        )
        return ResponseFormatter.format(
            execution_id, generated.payload.answer, RagStatus.ANSWERED, metrics, citations
        )
