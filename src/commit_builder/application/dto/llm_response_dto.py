from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponseDTO:
    content: str
    model_used: str
    prompt_used: str
    tokens_used: int | None
    duration_ms: int
