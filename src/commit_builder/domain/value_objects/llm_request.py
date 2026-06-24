from __future__ import annotations

from dataclasses import dataclass

from commit_builder.domain.entities.provider import Provider


@dataclass(frozen=True)
class LLMRequest:
    system_prompt: str
    user_message: str
    provider: Provider
    user_description: str | None = None
