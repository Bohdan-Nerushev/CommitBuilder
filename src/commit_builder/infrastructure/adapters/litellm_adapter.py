import time
from typing import Any

import litellm
from litellm.exceptions import APIConnectionError, Timeout

from commit_builder.domain.exceptions import LLMConnectionError, LLMTimeoutError
from commit_builder.domain.ports.llm_port import LLMPort
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.domain.value_objects.llm_request import LLMRequest
from commit_builder.domain.value_objects.llm_response import LLMResponse


class LiteLLMAdapter:
    _CONNECT_TIMEOUT: float = 10.0
    _READ_TIMEOUT: float = 120.0
    _MAX_RETRIES: int = 3
    _MAX_USER_MESSAGE_LEN: int = 380000
    _MAX_USER_DESCRIPTION_LEN: int = 20000

    def __init__(self, secret_port: SecretPort) -> None:
        self._secret_port = secret_port

    def send_request(self, request: LLMRequest) -> LLMResponse:
        if len(request.user_message) > self._MAX_USER_MESSAGE_LEN:
            raise ValueError(
                f"User message exceeds maximum allowed length of {self._MAX_USER_MESSAGE_LEN} characters"
            )
        if request.user_description and len(request.user_description) > self._MAX_USER_DESCRIPTION_LEN:
            raise ValueError(
                f"User description exceeds maximum allowed length of {self._MAX_USER_DESCRIPTION_LEN} characters"
            )

        api_key = self._secret_port.retrieve(
            "commit-builder", request.provider.name
        )
        messages = self._build_messages(request)
        start = time.monotonic()
        response = self._call_completion(
            request.provider.model, messages, api_key
        )
        return self._build_response(response, request, start)

    def validate_connection(self) -> bool:
        return True

    def _call_completion(
        self, model: str, messages: list[dict[str, Any]], api_key: str | None
    ) -> litellm.ModelResponse:
        try:
            return litellm.completion(
                model=model,
                messages=messages,
                api_key=api_key,
                timeout=self._READ_TIMEOUT,
                num_retries=self._MAX_RETRIES,
            )
        except Timeout as exc:
            raise LLMTimeoutError("LLM request timed out") from exc
        except APIConnectionError as exc:
            raise LLMConnectionError("Cannot connect to LLM API") from exc

    def _build_response(
        self,
        response: litellm.ModelResponse,
        request: LLMRequest,
        start_time: float,
    ) -> LLMResponse:
        duration_ms = int((time.monotonic() - start_time) * 1000)
        content = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else None
        return LLMResponse(
            content=content,
            model_used=request.provider.model,
            prompt_used=request.system_prompt,
            tokens_used=tokens,
            duration_ms=duration_ms,
        )

    def _build_messages(self, request: LLMRequest) -> list[dict[str, Any]]:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": request.system_prompt}
        ]
        if request.user_description:
            messages.append(
                {
                    "role": "user",
                    "content": f"User note: {request.user_description}",
                }
            )
        messages.append({"role": "user", "content": request.user_message})
        return messages


# Ensure protocol compliance
_llm_port_compliance: LLMPort = LiteLLMAdapter(secret_port=None)  # type: ignore
