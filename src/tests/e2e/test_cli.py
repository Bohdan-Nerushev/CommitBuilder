from pathlib import Path

from typer.testing import CliRunner

from commit_builder.cli.app import app
from commit_builder.domain.entities.prompt import Prompt, PromptType
from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.git_port import GitPort
from commit_builder.domain.ports.llm_port import LLMPort
from commit_builder.domain.ports.prompt_port import PromptPort
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.domain.value_objects.git_change import GitChange
from commit_builder.domain.value_objects.llm_response import LLMResponse
from commit_builder.infrastructure.factories.adapter_factory import AdapterFactory

runner = CliRunner()


def test_cli_help() -> None:
    res = runner.invoke(app, ["--help"])
    assert res.exit_code == 0
    assert "AI-powered git commit assistant" in res.output


def test_cli_version() -> None:
    res = runner.invoke(app, ["version"])
    assert res.exit_code == 0
    assert "CommitBuilder version" in res.output


def test_cli_update(mocker) -> None:
    config_port = mocker.Mock(spec=ConfigPort)
    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )

    res = runner.invoke(app, ["update"])
    assert res.exit_code == 0
    assert "Configuration validated" in res.output
    config_port.load.assert_called_once()


def test_cli_create_name_not_git_repo(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    git_port.is_git_repository.return_value = False
    mocker.patch.object(
        AdapterFactory, "create_git_port", return_value=git_port
    )

    res = runner.invoke(app, ["create", "name"])
    assert res.exit_code == 1
    assert "Error: Not a git repository" in res.output


def test_cli_create_name_success(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    git_port.is_git_repository.return_value = True
    git_port.get_changes.return_value = GitChange(
        status="M file.py", diff="diff content", staged_diff=""
    )

    config_port = mocker.Mock(spec=ConfigPort)
    config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {"model": "gpt-4", "key_ref": "secret/openai"}
        },
        "prompts": {"default_commit": "commit_naming"},
    }

    prompt_port = mocker.Mock(spec=PromptPort)
    prompt_port.find_by_name.return_value = Prompt(
        name="commit_naming",
        content="System Commit Prompt",
        prompt_type=PromptType.COMMIT_NAME,
    )

    llm_port = mocker.Mock(spec=LLMPort)
    llm_port.send_request.return_value = LLMResponse(
        content="feat: add CLI commands",
        model_used="gpt-4",
        prompt_used="commit_naming",
        tokens_used=12,
        duration_ms=150,
    )

    mocker.patch.object(
        AdapterFactory, "create_git_port", return_value=git_port
    )
    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )
    mocker.patch.object(
        AdapterFactory, "create_prompt_port", return_value=prompt_port
    )
    mocker.patch.object(
        AdapterFactory, "create_llm_port", return_value=llm_port
    )

    # Invoke create name command and feed description via stdin
    res = runner.invoke(app, ["create", "name"], input="Refactoring tests\n")
    assert res.exit_code == 0
    assert "feat: add CLI commands" in res.output


def test_cli_review_success(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    git_port.is_git_repository.return_value = True
    git_port.get_diff_between_commits.return_value = "diff between hash1 and hash2"

    config_port = mocker.Mock(spec=ConfigPort)
    config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {"model": "gpt-4", "key_ref": "secret/openai"}
        },
        "prompts": {"default_diff": "code_diff"},
    }

    prompt_port = mocker.Mock(spec=PromptPort)
    prompt_port.find_by_name.return_value = Prompt(
        name="code_diff",
        content="Diff Prompt",
        prompt_type=PromptType.CODE_DIFF,
    )

    llm_port = mocker.Mock(spec=LLMPort)
    llm_port.send_request.return_value = LLMResponse(
        content="Diff review",
        model_used="gpt-4",
        prompt_used="code_diff",
        tokens_used=20,
        duration_ms=200,
    )

    mocker.patch.object(
        AdapterFactory, "create_git_port", return_value=git_port
    )
    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )
    mocker.patch.object(
        AdapterFactory, "create_prompt_port", return_value=prompt_port
    )
    mocker.patch.object(
        AdapterFactory, "create_llm_port", return_value=llm_port
    )

    res = runner.invoke(app, ["review", "abcdef1", "1234567"])
    assert res.exit_code == 0
    assert "Diff review" in res.output


def test_cli_review_invalid_hashes(mocker) -> None:
    from commit_builder.domain.exceptions import InvalidCommitReferenceError

    git_port = mocker.Mock(spec=GitPort)
    git_port.is_git_repository.return_value = True
    git_port.get_diff_between_commits.side_effect = InvalidCommitReferenceError(
        "Invalid commit reference: 'short'"
    )

    mocker.patch.object(
        AdapterFactory, "create_git_port", return_value=git_port
    )

    config_port = mocker.Mock(spec=ConfigPort)
    config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {"openai": {"model": "gpt-4", "key_ref": "secret/openai"}},
        "prompts": {"default_diff": "code_diff"},
    }
    prompt_port = mocker.Mock(spec=PromptPort)
    prompt_port.find_by_name.return_value = Prompt(
        name="code_diff",
        content="Diff Prompt",
        prompt_type=PromptType.CODE_DIFF,
    )
    llm_port = mocker.Mock(spec=LLMPort)

    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )
    mocker.patch.object(
        AdapterFactory, "create_prompt_port", return_value=prompt_port
    )
    mocker.patch.object(
        AdapterFactory, "create_llm_port", return_value=llm_port
    )

    res = runner.invoke(app, ["review", "short", "invalid-hash-1234"])
    assert res.exit_code == 1
    assert "Error: Invalid commit reference: 'short'" in res.output


def test_cli_provider_workflow(mocker) -> None:
    config_port = mocker.Mock(spec=ConfigPort)
    config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {
                "model": "gpt-4",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            }
        },
    }
    secret_port = mocker.Mock(spec=SecretPort)

    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )
    mocker.patch.object(
        AdapterFactory, "create_secret_port", return_value=secret_port
    )

    # Test provider list
    res_list = runner.invoke(app, ["provider", "list"])
    assert res_list.exit_code == 0
    assert "openai" in res_list.output

    # Test provider add
    res_add = runner.invoke(
        app,
        [
            "provider",
            "add",
            "--name",
            "claude",
            "--model",
            "claude-3",
            "--key",
            "key123",
        ],
    )
    assert res_add.exit_code == 0
    assert "Provider 'claude' added successfully" in res_add.output
    secret_port.store.assert_called_once_with(
        "commit-builder", "claude", "key123"
    )

    # Test provider select
    res_select = runner.invoke(app, ["provider", "select", "--name", "claude"])
    assert res_select.exit_code == 0
    assert "Provider 'claude' set as default successfully" in res_select.output
    config_port.save.assert_called()


def test_cli_prompt_workflow(mocker) -> None:
    prompt_port = mocker.Mock(spec=PromptPort)
    prompt = Prompt(
        name="custom_prompt",
        content="Hello Prompt",
        prompt_type=PromptType.CUSTOM,
        is_system=False,
    )
    prompt_port.list_all.return_value = [prompt]
    prompt_port.find_by_name.return_value = prompt

    mocker.patch.object(
        AdapterFactory, "create_prompt_port", return_value=prompt_port
    )

    # Test prompt list
    res_list = runner.invoke(app, ["prompt", "list"])
    assert res_list.exit_code == 0
    assert "custom_prompt" in res_list.output

    # Test prompt show
    res_show = runner.invoke(app, ["prompt", "show", "custom_prompt"])
    assert res_show.exit_code == 0
    assert "Hello Prompt" in res_show.output

    # Test prompt copy
    def mock_find_by_name(n: str) -> Prompt | None:
        if n == "custom_prompt":
            return prompt
        return None

    prompt_port.find_by_name.side_effect = mock_find_by_name
    res_copy = runner.invoke(
        app, ["prompt", "copy", "custom_prompt", "copied_prompt"]
    )
    assert res_copy.exit_code == 0
    assert "Prompt 'custom_prompt' copied to" in res_copy.output

    # Test prompt run (custom)
    config_port = mocker.Mock(spec=ConfigPort)
    config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {"model": "gpt-4", "key_ref": "secret/openai"}
        },
    }
    llm_port = mocker.Mock(spec=LLMPort)
    llm_port.send_request.return_value = LLMResponse(
        content="AI output",
        model_used="gpt-4",
        prompt_used="custom",
        tokens_used=10,
        duration_ms=100,
    )
    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )
    mocker.patch.object(
        AdapterFactory, "create_llm_port", return_value=llm_port
    )

    res_run = runner.invoke(app, ["prompt", "run", "Help me code"])
    assert res_run.exit_code == 0
    assert "AI output" in res_run.output


def test_cli_update_full(mocker) -> None:
    mocker.patch(
        "commit_builder.cli.commands.update._get_install_dir",
        return_value=Path("/opt/commit-builder")
    )
    
    mock_updater = mocker.patch("commit_builder.cli.commands.update.AppUpdater")
    instance = mock_updater.return_value
    
    res = runner.invoke(app, ["update", "v0.2.0"])
    
    assert res.exit_code == 0
    instance.backup_config.assert_called_once()
    instance.check_git_repository.assert_called_once()
    instance.fetch_tags.assert_called_once()
    instance.checkout_target.assert_called_once_with("v0.2.0")
    instance.pull_if_needed.assert_called_once_with("v0.2.0")
    instance.install_dependencies.assert_called_once()
    instance.run_migrations.assert_called_once()
    instance.verify_version.assert_called_once()
    assert "successfully updated to v0.2.0" in res.output


def test_cli_update_full_latest(mocker) -> None:
    mocker.patch(
        "commit_builder.cli.commands.update._get_install_dir",
        return_value=Path("/opt/commit-builder")
    )
    
    mock_updater = mocker.patch("commit_builder.cli.commands.update.AppUpdater")
    instance = mock_updater.return_value
    instance.resolve_latest_tag.return_value = "v1.0.0"
    
    res = runner.invoke(app, ["update", "--latest"])
    
    assert res.exit_code == 0
    instance.backup_config.assert_called_once()
    instance.check_git_repository.assert_called_once()
    instance.fetch_tags.assert_called_once()
    instance.resolve_latest_tag.assert_called_once()
    instance.checkout_target.assert_called_once_with("v1.0.0")
    instance.pull_if_needed.assert_called_once_with("v1.0.0")
    instance.install_dependencies.assert_called_once()
    instance.run_migrations.assert_called_once()
    instance.verify_version.assert_called_once()
    assert "successfully updated to v1.0.0" in res.output


def test_cli_uninstall_aborted(mocker) -> None:
    mock_confirm = mocker.patch("typer.confirm", return_value=False)
    
    res = runner.invoke(app, ["uninstall"])
    
    assert res.exit_code == 0
    assert "Aborted" in res.output
    mock_confirm.assert_called_once_with("Are you sure you want to uninstall CommitBuilder?")


def test_cli_uninstall_success(mocker) -> None:
    mocker.patch("typer.confirm", return_value=True)
    mocker.patch(
        "commit_builder.cli.commands.uninstall._get_install_dir",
        return_value=Path("/opt/commit-builder")
    )
    
    mock_uninstaller = mocker.patch("commit_builder.cli.commands.uninstall.AppUninstaller")
    instance = mock_uninstaller.return_value
    
    res = runner.invoke(app, ["uninstall"])
    
    assert res.exit_code == 0
    instance.remove_keys.assert_called_once()
    instance.remove_symlinks.assert_called_once()
    instance.remove_install_dir.assert_called_once()
    instance.remove_config_dir.assert_called_once()
    instance.remove_logs_dir.assert_called_once()
    assert "successfully uninstalled" in res.output


def test_cli_provider_remove_with_key_deletion(mocker) -> None:
    mock_confirm = mocker.patch("typer.confirm", return_value=True)
    mock_use_case = mocker.patch("commit_builder.cli.commands.provider.ManageProviderUseCase")
    instance = mock_use_case.return_value
    
    res = runner.invoke(app, ["provider", "remove", "--name", "openai"])
    
    assert res.exit_code == 0
    mock_confirm.assert_called_once_with("Do you want to delete the API key?")
    called_req = instance.execute.call_args[0][0]
    assert called_req.action == "remove"
    assert called_req.name == "openai"
    assert called_req.delete_key is True
    assert "removed successfully" in res.output


def test_cli_provider_remove_no_key_deletion(mocker) -> None:
    mock_confirm = mocker.patch("typer.confirm", return_value=False)
    mock_use_case = mocker.patch("commit_builder.cli.commands.provider.ManageProviderUseCase")
    instance = mock_use_case.return_value
    
    res = runner.invoke(app, ["provider", "remove", "--name", "openai"])
    
    assert res.exit_code == 0
    mock_confirm.assert_called_once_with("Do you want to delete the API key?")
    called_req = instance.execute.call_args[0][0]
    assert called_req.action == "remove"
    assert called_req.name == "openai"
    assert called_req.delete_key is False
    assert "removed successfully" in res.output


def test_cli_provider_update(mocker) -> None:
    config_port = mocker.Mock(spec=ConfigPort)
    config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {
                "model": "gpt-4",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            }
        },
    }
    secret_port = mocker.Mock(spec=SecretPort)

    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )
    mocker.patch.object(
        AdapterFactory, "create_secret_port", return_value=secret_port
    )

    res_update = runner.invoke(
        app,
        [
            "provider",
            "update",
            "--name",
            "openai",
            "--model",
            "gpt-4o-mini",
            "--key",
            "newkey123",
        ],
    )
    assert res_update.exit_code == 0
    assert "Provider 'openai' updated successfully" in res_update.output
    secret_port.store.assert_called_once_with(
        "commit-builder", "openai", "newkey123"
    )
    config_port.save.assert_called()


def test_cli_create_name_with_copy_success(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    git_port.is_git_repository.return_value = True
    git_port.get_changes.return_value = GitChange(
        status="M file.py", diff="diff content", staged_diff=""
    )

    config_port = mocker.Mock(spec=ConfigPort)
    config_port.load.return_value = {
        "general": {"default_provider": "gemini"},
        "providers": {
            "gemini": {"model": "gemini/gemini-3.1-flash-lite", "key_ref": "secret/gemini"}
        },
        "prompts": {"default_commit": "commit_naming"},
    }

    prompt_port = mocker.Mock(spec=PromptPort)
    prompt_port.find_by_name.return_value = Prompt(
        name="commit_naming",
        content="System Commit Prompt",
        prompt_type=PromptType.COMMIT_NAME,
    )

    llm_port = mocker.Mock(spec=LLMPort)
    llm_port.send_request.return_value = LLMResponse(
        content="feat: add CLI commands",
        model_used="gemini/gemini-3.1-flash-lite",
        prompt_used="commit_naming",
        tokens_used=12,
        duration_ms=150,
    )

    mocker.patch.object(
        AdapterFactory, "create_git_port", return_value=git_port
    )
    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )
    mocker.patch.object(
        AdapterFactory, "create_prompt_port", return_value=prompt_port
    )
    mocker.patch.object(
        AdapterFactory, "create_llm_port", return_value=llm_port
    )

    # Mock clipboard utilities
    mock_shutil_which = mocker.patch("shutil.which")
    mock_subprocess_run = mocker.patch("subprocess.run")

    # Simulate xclip being available
    def mock_which(cmd):
        if cmd == "xclip":
            return "/usr/bin/xclip"
        return None
    mock_shutil_which.side_effect = mock_which

    res = runner.invoke(app, ["create", "name"], input="Refactoring tests\n")
    assert res.exit_code == 0
    assert "feat: add CLI commands" in res.output
    assert "Commit command copied to clipboard!" in res.output

    mock_subprocess_run.assert_called_once_with(
        ["xclip", "-selection", "clipboard"],
        input=b"feat: add CLI commands",
        check=True
    )


def test_cli_create_name_with_no_copy(mocker) -> None:
    git_port = mocker.Mock(spec=GitPort)
    git_port.is_git_repository.return_value = True
    git_port.get_changes.return_value = GitChange(
        status="M file.py", diff="diff content", staged_diff=""
    )

    config_port = mocker.Mock(spec=ConfigPort)
    config_port.load.return_value = {
        "general": {"default_provider": "gemini"},
        "providers": {
            "gemini": {"model": "gemini/gemini-3.1-flash-lite", "key_ref": "secret/gemini"}
        },
        "prompts": {"default_commit": "commit_naming"},
    }

    prompt_port = mocker.Mock(spec=PromptPort)
    prompt_port.find_by_name.return_value = Prompt(
        name="commit_naming",
        content="System Commit Prompt",
        prompt_type=PromptType.COMMIT_NAME,
    )

    llm_port = mocker.Mock(spec=LLMPort)
    llm_port.send_request.return_value = LLMResponse(
        content="feat: add CLI commands",
        model_used="gemini/gemini-3.1-flash-lite",
        prompt_used="commit_naming",
        tokens_used=12,
        duration_ms=150,
    )

    mocker.patch.object(
        AdapterFactory, "create_git_port", return_value=git_port
    )
    mocker.patch.object(
        AdapterFactory, "create_config_port", return_value=config_port
    )
    mocker.patch.object(
        AdapterFactory, "create_prompt_port", return_value=prompt_port
    )
    mocker.patch.object(
        AdapterFactory, "create_llm_port", return_value=llm_port
    )

    mock_shutil_which = mocker.patch("shutil.which")

    res = runner.invoke(app, ["create", "name", "--no-copy"], input="Refactoring tests\n")
    assert res.exit_code == 0
    assert "feat: add CLI commands" in res.output
    assert "Commit command copied to clipboard!" not in res.output
    mock_shutil_which.assert_not_called()


