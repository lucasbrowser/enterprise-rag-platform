from dataclasses import dataclass

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from openai import APIError

from app.core.config import get_settings
from app.rag.models import GenerationPayload


class RagProviderUnavailable(Exception):
    """The configured LLM could not produce a response."""


@dataclass(frozen=True)
class GenerationResult:
    payload: GenerationPayload
    model: str
    input_tokens: int | None
    output_tokens: int | None


class LangChainOpenAIProvider:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key or not settings.llm_model.strip():
            raise RagProviderUnavailable("RAG provider configuration is incomplete.")
        self._model_name = settings.llm_model
        self._model = ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.openai_api_key,
            timeout=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
            max_tokens=settings.llm_max_output_tokens,
            temperature=settings.llm_temperature,
        ).with_structured_output(GenerationPayload, include_raw=True)

    def generate(self, system_prompt: str, user_message: str) -> GenerationResult:
        try:
            result = self._model.invoke(
                [SystemMessage(content=system_prompt), HumanMessage(content=user_message)]
            )
        except (APIError, TimeoutError, OSError) as error:
            raise RagProviderUnavailable("RAG provider is temporarily unavailable.") from error

        payload = result.get("parsed")
        if not isinstance(payload, GenerationPayload):
            raise RagProviderUnavailable("RAG provider returned an invalid response.")

        raw = result.get("raw")
        usage = getattr(raw, "usage_metadata", None) or {}
        response_metadata = getattr(raw, "response_metadata", None) or {}
        model = response_metadata.get("model_name") or self._model_name
        return GenerationResult(
            payload=payload,
            model=model,
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
        )
