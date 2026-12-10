from dataclasses import dataclass
from enum import StrEnum


class PromptType(StrEnum):
    COMMIT_NAME = "COMMIT_NAME"
    CODE_REVIEW = "CODE_REVIEW"
    CODE_DIFF = "CODE_DIFF"
    CUSTOM = "CUSTOM"


@dataclass
class Prompt:
    name: str
    content: str
    prompt_type: PromptType
    is_system: bool = False
    is_active: bool = True

    def is_editable(self) -> bool:
        return not self.is_system
