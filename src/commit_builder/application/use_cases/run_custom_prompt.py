from dataclasses import dataclass
from typing import Any

from commit_builder.application.dto.llm_response_dto import LLMResponseDTO
from commit_builder.domain.entities.provider import Provider
from commit_builder.domain.exceptions import ProviderNotFoundError
from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.llm_port import LLMPort
from commit_builder.domain.value_objects.llm_request import LLMRequest


@dataclass(frozen=True)
class RunCustomPromptRequest:
    user_message: str
    system_prompt: str = "You are a helpful assistant."
    ai_override: str | None = None


class RunCustomPromptUseCase:
    def __init__(self, llm_port: LLMPort, config_port: ConfigPort) -> None:
        self._llm_port = llm_port
        self._config_port = config_port

    def execute(self, request: RunCustomPromptRequest) -> LLMResponseDTO:
        config = self._config_port.load()
        provider = self._get_provider(config, request.ai_override)

        llm_request = LLMRequest(
            provider=provider,
            system_prompt=request.system_prompt,
            user_message=request.user_message,
            user_description=None,
        )

        res = self._llm_port.send_request(llm_request)
        return LLMResponseDTO(
            content=res.content,
            model_used=res.model_used,
            prompt_used=res.prompt_used,
            tokens_used=res.tokens_used,
            duration_ms=res.duration_ms,
        )

    def _get_provider(
        self, config: dict[str, Any], ai_override: str | None
    ) -> Provider:
        provider_name = ai_override or config.get("general", {}).get(
            "default_provider"
        )
        if not provider_name:
            raise ProviderNotFoundError("Default provider not set")

        providers = config.get("providers", {})
        if provider_name not in providers:
            raise ProviderNotFoundError(f"Provider '{provider_name}' not found")

        prov_data = providers[provider_name]
        return Provider(
            name=provider_name,
            model=prov_data.get("model", ""),
            key_ref=prov_data.get("key_ref", ""),
            is_default=prov_data.get("is_default", False),
        )
