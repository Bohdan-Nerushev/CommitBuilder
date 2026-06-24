from dataclasses import dataclass


@dataclass
class Provider:
    name: str
    model: str
    key_ref: str
    is_default: bool = False

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Provider name cannot be empty")
        if not self.model:
            raise ValueError("Provider model cannot be empty")
