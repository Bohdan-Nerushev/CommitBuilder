from dataclasses import dataclass


@dataclass(frozen=True)
class ReviewCommitsRequest:
    hash1: str
    hash2: str
    user_description: str | None = None
    ai_override: str | None = None
    prompt_override: str | None = None
