from typing import Any

import structlog

from commit_builder.application.dto.create_request import CreateCommitNameRequest
from commit_builder.application.dto.llm_response_dto import LLMResponseDTO
from commit_builder.domain.entities.prompt import Prompt
from commit_builder.domain.entities.provider import Provider
from commit_builder.domain.exceptions import (
    GitRepositoryNotFoundError,
    PromptNotFoundError,
    ProviderNotFoundError,
)
from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.git_port import GitPort
from commit_builder.domain.ports.llm_port import LLMPort
from commit_builder.domain.ports.prompt_port import PromptPort
from commit_builder.domain.value_objects.llm_request import LLMRequest

logger = structlog.get_logger()


class CreateCommitNameUseCase:
    def __init__(
        self,
        git_port: GitPort,
        llm_port: LLMPort,
        prompt_port: PromptPort,
        config_port: ConfigPort,
    ) -> None:
        self._git_port = git_port
        self._llm_port = llm_port
        self._prompt_port = prompt_port
        self._config_port = config_port

    def execute(self, request: CreateCommitNameRequest) -> LLMResponseDTO:
        logger.info(
            "Starting commit name generation",
            provider_override=request.ai_override,
            prompt_override=request.prompt_override,
            with_review=request.with_review,
        )

        if not self._git_port.is_git_repository():
            logger.error("Git repository not found")
            raise GitRepositoryNotFoundError("Not a git repository")

        try:
            config = self._config_port.load()
            provider = self._get_provider(config, request.ai_override)
            prompt_name = request.prompt_override or config.get(
                "prompts", {}
            ).get("default_commit", "commit_naming")
            prompt = self._get_prompt(prompt_name)
        except Exception as e:
            logger.error("Failed to load provider or prompt configuration", error=str(e))
            raise

        changes = self._git_port.get_changes()
        if changes.is_empty() and (not request.user_description or not request.user_description.strip()):
            logger.info("No changes detected and no user description provided, skipping LLM request")
            return LLMResponseDTO(
                content="There were no changes in Git, so there’s nothing to commit 😊",
                model_used=provider.model,
                prompt_used=prompt.name,
                tokens_used=0,
                duration_ms=0,
            )

        if changes.staged_diff.strip():
            user_message = (
                f"Branch:\n{changes.branch}\n\n"
                f"Status:\n{changes.status}\n\n"
                f"Staged Diff:\n{changes.staged_diff}"
            )
        else:
            user_message = (
                f"Branch:\n{changes.branch}\n\n"
                f"Status:\n{changes.status}\n\n"
                f"Diff:\n{changes.diff}"
            )

        llm_request = LLMRequest(
            provider=provider,
            system_prompt=prompt.content,
            user_message=user_message,
            user_description=request.user_description,
        )

        logger.info(
            "Sending commit name request to LLM",
            provider=provider.name,
            model=provider.model,
            prompt_name=prompt.name,
        )

        try:
            res = self._llm_port.send_request(llm_request)
        except Exception as e:
            logger.error("LLM request failed during commit name generation", error=str(e))
            raise

        tokens = res.tokens_used
        duration = res.duration_ms
        content = res.content

        if request.with_review:
            from commit_builder.application.use_cases.review_code import (
                ReviewCodeUseCase,
            )

            review_use_case = ReviewCodeUseCase(
                git_port=self._git_port,
                llm_port=self._llm_port,
                prompt_port=self._prompt_port,
                config_port=self._config_port,
            )
            review_res = review_use_case.execute(request)
            content = f"{content}\n\n=== Code Review ===\n{review_res.content}"
            if tokens is not None and review_res.tokens_used is not None:
                tokens += review_res.tokens_used
            elif review_res.tokens_used is not None:
                tokens = review_res.tokens_used
            duration += review_res.duration_ms

        logger.info(
            "Successfully generated commit name",
            model_used=provider.model,
            prompt_used=prompt.name,
            tokens_used=tokens,
            duration_ms=duration,
        )

        return LLMResponseDTO(
            content=content,
            model_used=provider.model,
            prompt_used=prompt.name,
            tokens_used=tokens,
            duration_ms=duration,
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

    def _get_prompt(self, name: str) -> Prompt:
        prompt = self._prompt_port.find_by_name(name)
        if not prompt:
            raise PromptNotFoundError(f"Prompt '{name}' not found")
        return prompt
