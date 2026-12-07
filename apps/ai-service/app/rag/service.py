from app.core.config import get_settings
from app.rag.citations import CitationValidator
from app.rag.context import ContextBuilder
from app.rag.models import RagRequest, RagResponse
from app.rag.prompts import PromptManager
from app.rag.provider import LangChainOpenAIProvider
from app.rag.workflow import RagWorkflow
from app.search.service import SemanticSearchService


class RagOrchestrator:
    """Compatibility facade that delegates one T-06 request to the T-07 graph."""

    def __init__(
        self,
        search_service: SemanticSearchService | None = None,
        context_builder: ContextBuilder | None = None,
        prompt_manager: PromptManager | None = None,
        provider_factory=None,
        citation_validator: CitationValidator | None = None,
    ) -> None:
        settings = get_settings()
        self._workflow = RagWorkflow(
            search_service=search_service or SemanticSearchService(),
            context_builder=context_builder or ContextBuilder(settings.rag_max_context_tokens),
            prompt_manager=prompt_manager or PromptManager(),
            provider_factory=provider_factory or LangChainOpenAIProvider,
            citation_validator=citation_validator or CitationValidator(),
        )

    def answer(self, request: RagRequest) -> RagResponse:
        return self._workflow.invoke(request)
