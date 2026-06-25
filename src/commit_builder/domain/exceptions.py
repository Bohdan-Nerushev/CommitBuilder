class CommitBuilderError(Exception):
    pass


class GitRepositoryNotFoundError(CommitBuilderError):
    pass


class ProviderNotFoundError(CommitBuilderError):
    pass


class ProviderAlreadyExistsError(CommitBuilderError):
    pass


class PromptNotFoundError(CommitBuilderError):
    pass


class PromptNotEditableError(CommitBuilderError):
    pass


class LLMConnectionError(CommitBuilderError):
    pass


class LLMTimeoutError(CommitBuilderError):
    pass


class ConfigurationError(CommitBuilderError):
    pass


class SecretNotFoundError(CommitBuilderError):
    pass


class InvalidCommitReferenceError(CommitBuilderError):
    pass

