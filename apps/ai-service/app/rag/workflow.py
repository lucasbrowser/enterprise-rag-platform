import logging
import time
from typing import Literal, TypedDict
from uuid import UUID, uuid4

from langgraph.graph import END, START, StateGraph
from openai import APIError

from app.ingestion.embeddings.provider import EmbeddingUnavailable
from app.rag.citations import CitationValidator
from app.rag.context import ContextBuilder
from app.rag.formatter import ResponseFormatter
from app.rag.models import (
    ContextSource,
    RagCitation,
    RagMetrics,
    RagNodeMetric,
    RagRequest,
    RagResponse,
    RagStatus,
)
from app.rag.prompts import PromptManager
from app.rag.provider import GenerationResult, RagProviderUnavailable
from app.search.models import SearchResponse
from app.search.service import SemanticSearchService

logger = logging.getLogger(__name__)

_NO_RESULTS = "Não encontrei documentos processados que correspondam à pergunta."
_INSUFFICIENT = "As fontes recuperadas não fornecem evidências suficientes para responder."
_INVALID_CITATIONS = (
    "Não foi possível validar as referências da resposta. Tente reformular a pergunta."
)
_PROCESSING_ERROR = "RAG processing is temporarily unavailable."
_MAX_GRAPH_STEPS = 8
_NODE_ORDER = (
    "initialize",
    "retrieve",
    "assess_evidence",
    "build_context",
    "generate_answer",
    "validate_citations",
    "finalize",
)


class RagGraphState(TypedDict, total=False):
    request: RagRequest
    execution_id: UUID
    started_at: float
    retrieval: SearchResponse
    context: str
    sources: list[ContextSource]
    generated: GenerationResult
    citations: list[RagCitation]
    answer: str
    status: RagStatus
    evidence_assessment: Literal["SUFFICIENT", "INSUFFICIENT", "NO_RESULTS"]
    citation_validation: Literal["VALID", "INVALID", "NOT_RUN"]
    failure_stage: str | None
    failure_status: RagStatus | None
    failure_type: str | None
    node_metrics: list[RagNodeMetric]
    transition_count: int
    retrieval_attempt_count: int
    llm_call_count: int
    response: RagResponse


class RagWorkflow:
    """Runs one stateless RAG request through deterministic LangGraph nodes."""

    def __init__(
        self,
        search_service: SemanticSearchService,
        context_builder: ContextBuilder,
        prompt_manager: PromptManager,
        provider_factory,
        citation_validator: CitationValidator,
    ) -> None:
        self._search = search_service
        self._context_builder = context_builder
        self._prompts = prompt_manager
        self._provider_factory = provider_factory
        self._citation_validator = citation_validator
        self._graph = self._build_graph()

    def invoke(self, request: RagRequest) -> RagResponse:
        if not isinstance(request, RagRequest):
            raise ValueError("RAG request state is invalid.")
        result = self._graph.invoke(
            {"request": request}, config={"recursion_limit": _MAX_GRAPH_STEPS}
        )
        response = result.get("response")
        if not isinstance(response, RagResponse):
            raise ValueError("RAG workflow returned an invalid state.")
        return response

    def _build_graph(self):
        graph = StateGraph(RagGraphState)
        graph.add_node("initialize", self._initialize)
        graph.add_node("retrieve", self._retrieve)
        graph.add_node("assess_evidence", self._assess_evidence)
        graph.add_node("build_context", self._build_context)
        graph.add_node("generate_answer", self._generate_answer)
        graph.add_node("validate_citations", self._validate_citations)
        graph.add_node("finalize", self._finalize)

        graph.add_edge(START, "initialize")
        graph.add_edge("initialize", "retrieve")
        graph.add_conditional_edges(
            "retrieve",
            self._after_retrieve,
            {"assess_evidence": "assess_evidence", "finalize": "finalize"},
        )
        graph.add_conditional_edges(
            "assess_evidence",
            self._after_assessment,
            {"build_context": "build_context", "finalize": "finalize"},
        )
        graph.add_conditional_edges(
            "build_context",
            self._after_context,
            {"generate_answer": "generate_answer", "finalize": "finalize"},
        )
        graph.add_conditional_edges(
            "generate_answer",
            self._after_generation,
            {"validate_citations": "validate_citations", "finalize": "finalize"},
        )
        graph.add_edge("validate_citations", "finalize")
        graph.add_edge("finalize", END)
        return graph.compile()

    @staticmethod
    def _record_node(
        state: RagGraphState,
        node: str,
        started: float,
        status: Literal["COMPLETED", "SKIPPED", "FAILED"] = "COMPLETED",
    ) -> tuple[list[RagNodeMetric], int]:
        metrics = [*state.get("node_metrics", [])]
        metrics.append(
            RagNodeMetric(
                node=node,
                status=status,
                duration_ms=max(0.0, (time.perf_counter() - started) * 1000),
            )
        )
        return metrics, state.get("transition_count", 0) + (1 if status != "SKIPPED" else 0)

    def _initialize(self, state: RagGraphState) -> RagGraphState:
        started = time.perf_counter()
        request = state.get("request")
        if not isinstance(request, RagRequest):
            raise ValueError("RAG request state is invalid.")
        node_metrics, transitions = self._record_node(state, "initialize", started)
        return {
            "execution_id": uuid4(),
            "started_at": started,
            "node_metrics": node_metrics,
            "transition_count": transitions,
            "retrieval_attempt_count": 0,
            "llm_call_count": 0,
            "citation_validation": "NOT_RUN",
        }

    def _retrieve(self, state: RagGraphState) -> RagGraphState:
        started = time.perf_counter()
        request = state["request"]
        try:
            retrieval = self._search.search(
                request.tenant_id,
                request.question,
                request.document_ids,
                request.content_types,
                request.top_k,
                request.threshold,
            )
        except Exception as error:
            node_metrics, transitions = self._record_node(state, "retrieve", started, "FAILED")
            failure_status = (
                RagStatus.PROVIDER_UNAVAILABLE
                if isinstance(error, (EmbeddingUnavailable, APIError))
                else RagStatus.PROCESSING_ERROR
            )
            return {
                "failure_stage": "retrieve",
                "failure_status": failure_status,
                "failure_type": type(error).__name__,
                "status": failure_status,
                "answer": _PROCESSING_ERROR,
                "node_metrics": node_metrics,
                "transition_count": transitions,
                "retrieval_attempt_count": 1,
            }

        node_metrics, transitions = self._record_node(state, "retrieve", started)
        return {
            "retrieval": retrieval,
            "node_metrics": node_metrics,
            "transition_count": transitions,
            "retrieval_attempt_count": 1,
        }

    def _assess_evidence(self, state: RagGraphState) -> RagGraphState:
        started = time.perf_counter()
        retrieval = state["retrieval"]
        if retrieval.results:
            assessment = "SUFFICIENT"
            status = None
            answer = None
        else:
            assessment = "NO_RESULTS"
            status = RagStatus.NO_RESULTS
            answer = _NO_RESULTS
        node_metrics, transitions = self._record_node(state, "assess_evidence", started)
        update: RagGraphState = {
            "evidence_assessment": assessment,
            "node_metrics": node_metrics,
            "transition_count": transitions,
        }
        if status is not None:
            update.update({"status": status, "answer": answer})
        return update

    def _build_context(self, state: RagGraphState) -> RagGraphState:
        started = time.perf_counter()
        try:
            context, sources = self._context_builder.build(state["retrieval"].results)
        except Exception as error:
            node_metrics, transitions = self._record_node(state, "build_context", started, "FAILED")
            return {
                "failure_stage": "build_context",
                "failure_status": RagStatus.PROCESSING_ERROR,
                "failure_type": type(error).__name__,
                "status": RagStatus.PROCESSING_ERROR,
                "answer": _PROCESSING_ERROR,
                "node_metrics": node_metrics,
                "transition_count": transitions,
            }

        node_metrics, transitions = self._record_node(state, "build_context", started)
        update: RagGraphState = {
            "context": context,
            "sources": sources,
            "node_metrics": node_metrics,
            "transition_count": transitions,
        }
        if not sources:
            update.update(
                {
                    "evidence_assessment": "INSUFFICIENT",
                    "status": RagStatus.INSUFFICIENT_EVIDENCE,
                    "answer": _INSUFFICIENT,
                }
            )
        return update

    def _generate_answer(self, state: RagGraphState) -> RagGraphState:
        started = time.perf_counter()
        try:
            provider = self._provider_factory()
        except Exception as error:
            node_metrics, transitions = self._record_node(
                state, "generate_answer", started, "FAILED"
            )
            failure_status = (
                RagStatus.PROVIDER_UNAVAILABLE
                if isinstance(error, RagProviderUnavailable)
                else RagStatus.PROCESSING_ERROR
            )
            return {
                "failure_stage": "generate_answer",
                "failure_status": failure_status,
                "failure_type": type(error).__name__,
                "status": failure_status,
                "answer": _PROCESSING_ERROR,
                "node_metrics": node_metrics,
                "transition_count": transitions,
            }

        try:
            request = state["request"]
            generated = provider.generate(
                self._prompts.system_prompt(),
                self._prompts.user_message(request.question, state["context"]),
            )
        except Exception as error:
            node_metrics, transitions = self._record_node(
                state, "generate_answer", started, "FAILED"
            )
            failure_status = (
                RagStatus.PROVIDER_UNAVAILABLE
                if isinstance(error, RagProviderUnavailable)
                else RagStatus.PROCESSING_ERROR
            )
            return {
                "failure_stage": "generate_answer",
                "failure_status": failure_status,
                "failure_type": type(error).__name__,
                "status": failure_status,
                "answer": _PROCESSING_ERROR,
                "node_metrics": node_metrics,
                "transition_count": transitions,
                "llm_call_count": 1,
            }

        node_metrics, transitions = self._record_node(state, "generate_answer", started)
        update: RagGraphState = {
            "generated": generated,
            "node_metrics": node_metrics,
            "transition_count": transitions,
            "llm_call_count": 1,
        }
        if generated.payload.status == "INSUFFICIENT_EVIDENCE":
            update.update(
                {
                    "evidence_assessment": "INSUFFICIENT",
                    "status": RagStatus.INSUFFICIENT_EVIDENCE,
                    "answer": _INSUFFICIENT,
                }
            )
        return update

    def _validate_citations(self, state: RagGraphState) -> RagGraphState:
        started = time.perf_counter()
        try:
            citations = self._citation_validator.validate(
                state["generated"].payload, state["sources"]
            )
        except Exception as error:
            node_metrics, transitions = self._record_node(
                state, "validate_citations", started, "FAILED"
            )
            return {
                "failure_stage": "validate_citations",
                "failure_status": RagStatus.PROCESSING_ERROR,
                "failure_type": type(error).__name__,
                "status": RagStatus.PROCESSING_ERROR,
                "answer": _PROCESSING_ERROR,
                "citation_validation": "INVALID",
                "node_metrics": node_metrics,
                "transition_count": transitions,
            }

        node_metrics, transitions = self._record_node(state, "validate_citations", started)
        if not citations:
            return {
                "citations": [],
                "citation_validation": "INVALID",
                "status": RagStatus.PROCESSING_ERROR,
                "answer": _INVALID_CITATIONS,
                "node_metrics": node_metrics,
                "transition_count": transitions,
            }
        return {
            "citations": citations,
            "citation_validation": "VALID",
            "status": RagStatus.ANSWERED,
            "answer": state["generated"].payload.answer,
            "node_metrics": node_metrics,
            "transition_count": transitions,
        }

    def _finalize(self, state: RagGraphState) -> RagGraphState:
        started = time.perf_counter()
        response_status = state.get("status", RagStatus.PROCESSING_ERROR)
        node_metrics = list(state.get("node_metrics", []))
        completed_nodes = {metric.node for metric in node_metrics}
        for node in _NODE_ORDER:
            if node not in completed_nodes and node != "finalize":
                node_metrics.append(RagNodeMetric(node=node, status="SKIPPED", duration_ms=0.0))

        node_metrics, transitions = self._record_node(
            {**state, "node_metrics": node_metrics}, "finalize", started
        )
        retrieval = state.get("retrieval")
        generated = state.get("generated")
        sources = state.get("sources", [])
        metrics = RagMetrics(
            retrieval_ms=retrieval.elapsed_ms if retrieval else 0.0,
            context_build_ms=sum(
                metric.duration_ms
                for metric in node_metrics
                if metric.node == "build_context" and metric.status == "COMPLETED"
            ),
            generation_ms=next(
                (
                    metric.duration_ms
                    for metric in node_metrics
                    if metric.node == "generate_answer" and metric.status == "COMPLETED"
                ),
                0.0,
            ),
            total_ms=max(0.0, (time.perf_counter() - state.get("started_at", started)) * 1000),
            retrieved_source_count=len(retrieval.results) if retrieval else 0,
            used_source_count=len(sources),
            cited_source_count=len(state.get("citations", [])),
            model=generated.model if generated else None,
            prompt_version=self._prompts.version,
            input_tokens=generated.input_tokens if generated else None,
            output_tokens=generated.output_tokens if generated else None,
            node_metrics=node_metrics,
            transition_count=transitions,
            retrieval_attempt_count=state.get("retrieval_attempt_count", 0),
            llm_call_count=state.get("llm_call_count", 0),
            evidence_assessment=state.get("evidence_assessment"),
            citation_validation=state.get("citation_validation", "NOT_RUN"),
            final_status=response_status,
            failure_stage=state.get("failure_stage"),
        )
        response = ResponseFormatter.format(
            state.get("execution_id", uuid4()),
            state.get("answer", _PROCESSING_ERROR),
            response_status,
            metrics,
            state.get("citations", []),
        )
        log_data = {
            "rag_execution_id": str(response.execution_id),
            "rag_status": response.status.value,
            "retrieval_elapsed_ms": round(metrics.retrieval_ms, 2),
            "context_build_elapsed_ms": round(metrics.context_build_ms, 2),
            "generation_elapsed_ms": round(metrics.generation_ms, 2),
            "total_elapsed_ms": round(metrics.total_ms, 2),
            "retrieved_source_count": metrics.retrieved_source_count,
            "used_source_count": metrics.used_source_count,
            "cited_source_count": metrics.cited_source_count,
            "transition_count": metrics.transition_count,
            "retrieval_attempt_count": metrics.retrieval_attempt_count,
            "llm_call_count": metrics.llm_call_count,
            "evidence_assessment": metrics.evidence_assessment,
            "citation_validation": metrics.citation_validation,
            "node_metrics": [metric.model_dump() for metric in metrics.node_metrics],
            "llm_model": metrics.model,
            "input_tokens": metrics.input_tokens,
            "output_tokens": metrics.output_tokens,
        }
        if state.get("failure_type"):
            log_data["error_type"] = state["failure_type"]
        logger.info("RAG execution completed", extra=log_data)
        return {"node_metrics": node_metrics, "transition_count": transitions, "response": response}

    @staticmethod
    def _after_retrieve(state: RagGraphState) -> str:
        return "finalize" if state.get("failure_stage") else "assess_evidence"

    @staticmethod
    def _after_assessment(state: RagGraphState) -> str:
        return "finalize" if state.get("status") == RagStatus.NO_RESULTS else "build_context"

    @staticmethod
    def _after_context(state: RagGraphState) -> str:
        return "finalize" if state.get("status") else "generate_answer"

    @staticmethod
    def _after_generation(state: RagGraphState) -> str:
        if state.get("failure_stage") or state.get("status") == RagStatus.INSUFFICIENT_EVIDENCE:
            return "finalize"
        return "validate_citations"
