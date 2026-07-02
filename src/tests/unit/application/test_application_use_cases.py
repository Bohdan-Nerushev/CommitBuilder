import pytest

from commit_builder.application import (
    CreateCommitNameRequest,
    CreateCommitNameUseCase,
    ManagePromptRequest,
    ManagePromptUseCase,
    ManageProviderRequest,
    ManageProviderUseCase,
    ReviewCommitsRequest,
    ReviewCommitsUseCase,
    RunCustomPromptRequest,
    RunCustomPromptUseCase,
)
from commit_builder.domain.entities.prompt import Prompt, PromptType
from commit_builder.domain.entities.provider import Provider
from commit_builder.domain.exceptions import (
    GitRepositoryNotFoundError,
)
from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.git_port import GitPort
from commit_builder.domain.ports.llm_port import LLMPort
from commit_builder.domain.ports.prompt_port import PromptPort
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.domain.value_objects.git_change import GitChange
from commit_builder.domain.value_objects.llm_response import LLMResponse

# --- CreateCommitNameUseCase Tests ---


def test_create_commit_name_success(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    llm_port = mocker.Mock(spec=LLMPort)
    prompt_port = mocker.Mock(spec=PromptPort)
    config_port = mocker.Mock(spec=ConfigPort)

    git_port.is_git_repository.return_value = True
    git_port.get_changes.return_value = GitChange(
        status="M file.py", diff="diff content", staged_diff="", branch="feature/ticket-123"
    )

    config_port.load.return_value = {
        "general": {"default_provider": "gemini"},
        "providers": {
            "gemini": {"model": "gemini/gemini-3.1-flash-lite", "key_ref": "secret/gemini"}
        },
        "prompts": {"default_commit": "commit_naming"},
    }

    prompt_port.find_by_name.return_value = Prompt(
        name="commit_naming", content="System Prompt Content", prompt_type=PromptType.COMMIT_NAME
    )

    llm_port.send_request.return_value = LLMResponse(
        content="feat: add tests",
        model_used="gemini/gemini-3.1-flash-lite",
        prompt_used="commit_naming",
        tokens_used=10,
        duration_ms=100,
    )

    use_case = CreateCommitNameUseCase(git_port, llm_port, prompt_port, config_port)
    req = CreateCommitNameRequest(user_description="Adding some unit tests")
    res = use_case.execute(req)

    assert res.content == "feat: add tests"
    assert res.model_used == "gemini/gemini-3.1-flash-lite"
    assert res.tokens_used == 10
    assert res.duration_ms == 100
    git_port.is_git_repository.assert_called_once()
    git_port.get_changes.assert_called_once()
    
    llm_port.send_request.assert_called_once()
    sent_request = llm_port.send_request.call_args[0][0]
    assert "Branch:\nfeature/ticket-123" in sent_request.user_message


def test_execute_with_empty_git_changes_returns_no_changes_message(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    llm_port = mocker.Mock(spec=LLMPort)
    prompt_port = mocker.Mock(spec=PromptPort)
    config_port = mocker.Mock(spec=ConfigPort)

    git_port.is_git_repository.return_value = True
    git_port.get_changes.return_value = GitChange(
        status="", diff="", staged_diff=""
    )

    config_port.load.return_value = {
        "general": {"default_provider": "gemini"},
        "providers": {
            "gemini": {"model": "gemini/gemini-3.1-flash-lite", "key_ref": "secret/gemini"}
        },
        "prompts": {"default_commit": "commit_naming"},
    }

    prompt_port.find_by_name.return_value = Prompt(
        name="commit_naming", content="System Prompt Content", prompt_type=PromptType.COMMIT_NAME
    )

    use_case = CreateCommitNameUseCase(git_port, llm_port, prompt_port, config_port)
    req = CreateCommitNameRequest()
    res = use_case.execute(req)

    assert res.content == "There were no changes in Git, so there’s nothing to commit 😊"
    assert res.model_used == "gemini/gemini-3.1-flash-lite"
    assert res.tokens_used == 0
    assert res.duration_ms == 0
    llm_port.send_request.assert_not_called()


def test_create_commit_name_not_git_repo(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    llm_port = mocker.Mock(spec=LLMPort)
    prompt_port = mocker.Mock(spec=PromptPort)
    config_port = mocker.Mock(spec=ConfigPort)

    git_port.is_git_repository.return_value = False

    use_case = CreateCommitNameUseCase(git_port, llm_port, prompt_port, config_port)
    req = CreateCommitNameRequest()

    with pytest.raises(GitRepositoryNotFoundError):
        use_case.execute(req)


def test_create_commit_name_with_review(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    llm_port = mocker.Mock(spec=LLMPort)
    prompt_port = mocker.Mock(spec=PromptPort)
    config_port = mocker.Mock(spec=ConfigPort)

    git_port.is_git_repository.return_value = True
    git_port.get_changes.return_value = GitChange(
        status="M file.py", diff="diff content", staged_diff=""
    )

    config_port.load.return_value = {
        "general": {"default_provider": "gemini"},
        "providers": {
            "gemini": {"model": "gemini/gemini-3.1-flash-lite", "key_ref": "secret/gemini"}
        },
        "prompts": {
            "default_commit": "commit_naming",
            "default_review": "code_review",
        },
    }

    # Custom lambda for finding prompts by name
    def mock_find_by_name(name: str) -> Prompt | None:
        if name == "commit_naming":
            return Prompt(
                name="commit_naming",
                content="System Commit Prompt",
                prompt_type=PromptType.COMMIT_NAME,
            )
        elif name == "code_review":
            return Prompt(
                name="code_review",
                content="System Review Prompt",
                prompt_type=PromptType.CODE_REVIEW,
            )
        return None

    prompt_port.find_by_name.side_effect = mock_find_by_name

    # Custom lambda for LLM responses
    def mock_send_request(request) -> LLMResponse:
        if request.system_prompt == "System Commit Prompt":
            return LLMResponse(
                content="feat: add review",
                model_used="gemini/gemini-3.1-flash-lite",
                prompt_used="commit_naming",
                tokens_used=10,
                duration_ms=100,
            )
        elif request.system_prompt == "System Review Prompt":
            return LLMResponse(
                content="No issues found.",
                model_used="gemini/gemini-3.1-flash-lite",
                prompt_used="code_review",
                tokens_used=15,
                duration_ms=120,
            )
        raise ValueError("Invalid prompt")

    llm_port.send_request.side_effect = mock_send_request

    use_case = CreateCommitNameUseCase(git_port, llm_port, prompt_port, config_port)
    req = CreateCommitNameRequest(with_review=True)
    res = use_case.execute(req)

    assert "feat: add review" in res.content
    assert "No issues found." in res.content
    assert res.tokens_used == 25
    assert res.duration_ms == 220


# --- ReviewCommitsUseCase Tests ---


def test_review_commits_success(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    llm_port = mocker.Mock(spec=LLMPort)
    prompt_port = mocker.Mock(spec=PromptPort)
    config_port = mocker.Mock(spec=ConfigPort)

    git_port.is_git_repository.return_value = True
    git_port.get_diff_between_commits.return_value = "diff between hash1 and hash2"

    config_port.load.return_value = {
        "general": {"default_provider": "gemini"},
        "providers": {
            "gemini": {"model": "gemini/gemini-3.1-flash-lite", "key_ref": "secret/gemini"}
        },
        "prompts": {"default_diff": "code_diff"},
    }

    prompt_port.find_by_name.return_value = Prompt(
        name="code_diff", content="Diff Prompt Content", prompt_type=PromptType.CODE_DIFF
    )

    llm_port.send_request.return_value = LLMResponse(
        content="Review comments here",
        model_used="gemini/gemini-3.1-flash-lite",
        prompt_used="code_diff",
        tokens_used=50,
        duration_ms=300,
    )

    use_case = ReviewCommitsUseCase(git_port, llm_port, prompt_port, config_port)
    req = ReviewCommitsRequest(hash1="hash1", hash2="hash2")
    res = use_case.execute(req)

    assert res.content == "Review comments here"
    assert res.model_used == "gemini/gemini-3.1-flash-lite"
    git_port.get_diff_between_commits.assert_called_once_with("hash1", "hash2")


def test_review_commits_not_git_repo(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    llm_port = mocker.Mock(spec=LLMPort)
    prompt_port = mocker.Mock(spec=PromptPort)
    config_port = mocker.Mock(spec=ConfigPort)

    git_port.is_git_repository.return_value = False

    use_case = ReviewCommitsUseCase(git_port, llm_port, prompt_port, config_port)
    req = ReviewCommitsRequest(hash1="hash1", hash2="hash2")

    with pytest.raises(GitRepositoryNotFoundError):
        use_case.execute(req)


# --- RunCustomPromptUseCase Tests ---


def test_run_custom_prompt_success(mocker) -> None:
    llm_port = mocker.Mock(spec=LLMPort)
    config_port = mocker.Mock(spec=ConfigPort)

    config_port.load.return_value = {
        "general": {"default_provider": "gemini"},
        "providers": {
            "gemini": {"model": "gemini/gemini-3.1-flash-lite", "key_ref": "secret/gemini"}
        },
    }

    llm_port.send_request.return_value = LLMResponse(
        content="Custom response",
        model_used="gemini/gemini-3.1-flash-lite",
        prompt_used="custom",
        tokens_used=5,
        duration_ms=50,
    )

    use_case = RunCustomPromptUseCase(llm_port, config_port)
    req = RunCustomPromptRequest(user_message="Hello AI")
    res = use_case.execute(req)

    assert res.content == "Custom response"
    assert res.model_used == "gemini/gemini-3.1-flash-lite"


# --- ManageProviderUseCase Tests ---


def test_manage_provider_use_case(mocker) -> None:
    config_port = mocker.Mock(spec=ConfigPort)
    secret_port = mocker.Mock(spec=SecretPort)

    config_port.load.return_value = {
        "general": {"default_provider": "gemini"},
        "providers": {
            "gemini": {
                "model": "gemini/gemini-3.1-flash-lite",
                "key_ref": "commit-builder/gemini",
                "is_default": True,
            }
        },
    }

    use_case = ManageProviderUseCase(config_port, secret_port)

    # Test list
    res_list = use_case.execute(ManageProviderRequest(action="list"))
    assert isinstance(res_list, list)
    assert len(res_list) == 1
    assert res_list[0].name == "gemini"

    # Test add
    res_add = use_case.execute(
        ManageProviderRequest(
            action="add",
            name="claude",
            model="claude-3",
            api_key="key123",
            is_default=False,
        )
    )
    assert isinstance(res_add, Provider)
    assert res_add.name == "claude"
    secret_port.store.assert_called_once_with("commit-builder", "claude", "key123")

    # Test select/set_default
    use_case.execute(ManageProviderRequest(action="select", name="claude"))
    config_port.save.assert_called()


# --- ManagePromptUseCase Tests ---


def test_manage_prompt_use_case(mocker) -> None:
    prompt_port = mocker.Mock(spec=PromptPort)
    prompt = Prompt(
        name="custom_prompt",
        content="Hello!",
        prompt_type=PromptType.CUSTOM,
        is_system=False,
    )
    prompt_port.find_by_name.return_value = prompt
    prompt_port.list_all.return_value = [prompt]

    use_case = ManagePromptUseCase(prompt_port)

    # Test list
    res_list = use_case.execute(ManagePromptRequest(action="list"))
    assert isinstance(res_list, list)
    assert len(res_list) == 1
    assert res_list[0].name == "custom_prompt"

    # Test show
    res_show = use_case.execute(
        ManagePromptRequest(action="show", name="custom_prompt")
    )
    assert isinstance(res_show, Prompt)
    assert res_show.name == "custom_prompt"

    # Test create
    prompt_port.find_by_name.return_value = None
    res_create = use_case.execute(
        ManagePromptRequest(
            action="create",
            name="new_prompt",
            content="Some Content",
            prompt_type="custom",
        )
    )
    assert isinstance(res_create, Prompt)
    assert res_create.name == "new_prompt"
    prompt_port.save.assert_called()
