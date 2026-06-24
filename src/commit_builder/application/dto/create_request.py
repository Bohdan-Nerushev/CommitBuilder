from dataclasses import dataclass


@dataclass(frozen=True)
class CreateCommitNameRequest:
    user_description: str | None = None
    ai_override: str | None = None
    prompt_override: str | None = None
    with_review: bool = False
