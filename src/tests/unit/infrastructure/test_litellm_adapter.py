import pytest
import respx
from httpx import Response

from commit_builder.domain.entities.provider import Provider
from commit_builder.domain.value_objects.llm_request import LLMRequest
from commit_builder.infrastructure.adapters.litellm_adapter import LiteLLMAdapter


class MockSecretPort:
    def retrieve(self, service: str, key: str) -> str | None:
        assert service == "commit-builder"
        assert key in ("openai", "claude")
        return "mock-key"

    def store(self, service: str, key: str, value: str) -> None:
        pass

    def delete(self, service: str, key: str) -> None:
        pass


@respx.mock
def test_litellm_adapter_send_request() -> None:
    route = respx.post("https://api.openai.com/v1/chat/completions").mock(
        return_value=Response(
            status_code=200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "feat(core): add awesome feature",
                        }
                    }
                ],
                "usage": {"total_tokens": 15},
            },
        )
    )

    provider = Provider(name="openai", model="openai/gpt-4o", key_ref="openai")
    request = LLMRequest(
        provider=provider,
        system_prompt="System prompt",
        user_message="git diff data",
        user_description="Short desc",
    )

    adapter = LiteLLMAdapter(secret_port=MockSecretPort())
    response = adapter.send_request(request)

    assert response.content == "feat(core): add awesome feature"
    assert response.model_used == "openai/gpt-4o"
    assert response.tokens_used == 15
    assert response.duration_ms >= 0
    assert route.called


def test_litellm_adapter_validation_guard() -> None:
    provider = Provider(name="openai", model="openai/gpt-4o", key_ref="openai")
    
    # Test user_message exceeds limit
    request_msg = LLMRequest(
        provider=provider,
        system_prompt="System prompt",
        user_message="a" * 380001,
        user_description="Desc",
    )
    adapter = LiteLLMAdapter(secret_port=MockSecretPort())
    with pytest.raises(
        ValueError, match="User message exceeds maximum allowed length"
    ):
        adapter.send_request(request_msg)

    # Test user_description exceeds limit
    request_desc = LLMRequest(
        provider=provider,
        system_prompt="System prompt",
        user_message="git diff",
        user_description="d" * 20001,
    )
    with pytest.raises(
        ValueError, match="User description exceeds maximum allowed length"
    ):
        adapter.send_request(request_desc)


def test_send_request_on_timeout_raises_llm_timeout_error(mocker) -> None:
    from litellm.exceptions import Timeout

    from commit_builder.domain.exceptions import LLMTimeoutError

    mocker.patch(
        "litellm.completion",
        side_effect=Timeout(
            model="gpt-4", llm_provider="openai", message="Request timed out"
        ),
    )

    provider = Provider(name="openai", model="openai/gpt-4o", key_ref="openai")
    request = LLMRequest(
        provider=provider,
        system_prompt="System prompt",
        user_message="git diff",
        user_description="Desc",
    )
    adapter = LiteLLMAdapter(secret_port=MockSecretPort())

    with pytest.raises(LLMTimeoutError, match="LLM request timed out"):
        adapter.send_request(request)
