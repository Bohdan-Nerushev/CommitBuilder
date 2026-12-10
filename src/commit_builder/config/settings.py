from pydantic import BaseModel, field_validator


class GeneralConfig(BaseModel):
    version: str = "0.2.4"
    config_version: int = 1
    default_provider: str = ""
    log_level: str = "INFO"
    input_timeout_seconds: int = 7

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if v.upper() not in allowed:
            raise ValueError(f"Log level must be one of {allowed}")
        return v.upper()


class ProviderConfig(BaseModel):
    model: str
    key_ref: str
    is_default: bool = False


class PromptsConfig(BaseModel):
    default_commit: str = "commit_naming"
    default_review: str = "code_review"
    default_diff: str = "code_diff"


class AppConfig(BaseModel):
    general: GeneralConfig = GeneralConfig()
    providers: dict[str, ProviderConfig] = {}
    prompts: PromptsConfig = PromptsConfig()
