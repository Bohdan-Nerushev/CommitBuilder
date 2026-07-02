from dataclasses import dataclass, field


@dataclass(frozen=True)
class GitChange:
    status: str
    diff: str
    staged_diff: str
    files_changed: tuple[str, ...] = field(default_factory=tuple)
    branch: str = ""

    def is_empty(self) -> bool:
        return not self.diff and not self.staged_diff

