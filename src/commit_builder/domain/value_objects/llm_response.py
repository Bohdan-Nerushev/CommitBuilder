from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model_used: str
    prompt_used: str
    tokens_used: int | None = None
    duration_ms: int = 0
