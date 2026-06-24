import os

import pytest

from commit_builder.domain.entities.provider import Provider
from commit_builder.domain.value_objects.llm_request import LLMRequest
from commit_builder.infrastructure.adapters.litellm_adapter import LiteLLMAdapter


class EnvSecretPort:

    def retrieve(self, service: str, key: str) -> str | None:
        return os.environ.get("CB_TEST_OPENAI_KEY")

    def store(self, service: str, key: str, value: str) -> None:
        pass

    def delete(self, service: str, key: str) -> None:
        pass


@pytest.mark.skipif(
    not os.environ.get("CB_TEST_OPENAI_KEY"),
    reason="CB_TEST_OPENAI_KEY environment variable is not set",
)
def test_openai_api_contract() -> None:
    provider = Provider(
        name="openai",
        model="openai/gpt-4o-mini",
        key_ref="openai_key",
    )
    request = LLMRequest(
        provider=provider,
        system_prompt="You are a helper. Respond with 'PONG'.",
        user_message="PING",
    )
    adapter = LiteLLMAdapter(secret_port=EnvSecretPort())
    response = adapter.send_request(request)

    assert response.content is not None
    assert isinstance(response.content, str)
    assert len(response.content) > 0
    assert response.model_used == "openai/gpt-4o-mini"
    assert response.tokens_used is not None
    assert response.tokens_used > 0
    assert response.duration_ms > 0
