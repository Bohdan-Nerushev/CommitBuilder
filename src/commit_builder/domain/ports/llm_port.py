from typing import Protocol

from commit_builder.domain.value_objects.llm_request import LLMRequest
from commit_builder.domain.value_objects.llm_response import LLMResponse


class LLMPort(Protocol):
    def send_request(self, request: LLMRequest) -> LLMResponse: ...
    def validate_connection(self) -> bool: ...
