from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.git_port import GitPort
from commit_builder.domain.ports.llm_port import LLMPort
from commit_builder.domain.ports.prompt_port import PromptPort
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.infrastructure.adapters.litellm_adapter import LiteLLMAdapter
from commit_builder.infrastructure.adapters.subprocess_git_adapter import (
    SubprocessGitAdapter,
)
from commit_builder.infrastructure.adapters.toml_config_adapter import (
    TomlConfigAdapter,
)
from commit_builder.infrastructure.adapters.toml_prompt_adapter import (
    TomlPromptAdapter,
)
from commit_builder.infrastructure.factories.secret_adapter_factory import (
    SecretAdapterFactory,
)


class AdapterFactory:
    def create_secret_port(self) -> SecretPort:
        return SecretAdapterFactory.get_adapter()

    def create_config_port(self) -> ConfigPort:
        return TomlConfigAdapter()

    def create_git_port(self) -> GitPort:
        return SubprocessGitAdapter()

    def create_prompt_port(self) -> PromptPort:
        return TomlPromptAdapter()

    def create_llm_port(self) -> LLMPort:
        return LiteLLMAdapter(self.create_secret_port())
