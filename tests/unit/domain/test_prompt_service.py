import pytest

from commit_builder.domain.entities.prompt import Prompt, PromptType
from commit_builder.domain.exceptions import (
    CommitBuilderError,
    PromptNotEditableError,
    PromptNotFoundError,
)
from commit_builder.domain.ports.prompt_port import PromptPort
from commit_builder.domain.services.prompt_service import PromptService


def test_prompt_service_list_all(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    prompts = [
        Prompt(name="p1", content="c1", prompt_type=PromptType.CUSTOM),
        Prompt(
            name="p2", content="c2", prompt_type=PromptType.COMMIT_NAME, is_system=True
        ),
    ]
    mock_port.list_all.return_value = prompts
    service = PromptService(mock_port)

    result = service.list_all()
    assert result == prompts
    mock_port.list_all.assert_called_once()


def test_prompt_service_show_success(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    prompt = Prompt(name="p1", content="c1", prompt_type=PromptType.CUSTOM)
    mock_port.find_by_name.return_value = prompt
    service = PromptService(mock_port)

    result = service.show("p1")
    assert result == prompt
    mock_port.find_by_name.assert_called_once_with("p1")


def test_prompt_service_show_not_found(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    mock_port.find_by_name.return_value = None
    service = PromptService(mock_port)

    with pytest.raises(PromptNotFoundError, match="Prompt 'p1' not found"):
        service.show("p1")


def test_prompt_service_create_success(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    mock_port.find_by_name.return_value = None
    service = PromptService(mock_port)

    result = service.create("p1", "c1", PromptType.CUSTOM)
    assert result.name == "p1"
    assert result.content == "c1"
    assert result.prompt_type == PromptType.CUSTOM
    mock_port.save.assert_called_once_with(result)


def test_prompt_service_create_already_exists(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    mock_port.find_by_name.return_value = Prompt(
        name="p1", content="c1", prompt_type=PromptType.CUSTOM
    )
    service = PromptService(mock_port)

    with pytest.raises(CommitBuilderError, match="Prompt 'p1' already exists"):
        service.create("p1", "c2", PromptType.CUSTOM)


def test_prompt_service_edit_success(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    prompt = Prompt(
        name="p1", content="c1", prompt_type=PromptType.CUSTOM, is_system=False
    )
    mock_port.find_by_name.return_value = prompt
    service = PromptService(mock_port)

    result = service.edit("p1", "new_content")
    assert result.content == "new_content"
    mock_port.save.assert_called_once_with(prompt)


def test_prompt_service_edit_system_prompt(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    prompt = Prompt(
        name="p1", content="c1", prompt_type=PromptType.CUSTOM, is_system=True
    )
    mock_port.find_by_name.return_value = prompt
    service = PromptService(mock_port)

    with pytest.raises(
        PromptNotEditableError, match="System prompt 'p1' cannot be edited"
    ):
        service.edit("p1", "new_content")


def test_prompt_service_delete_success(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    prompt = Prompt(
        name="p1", content="c1", prompt_type=PromptType.CUSTOM, is_system=False
    )
    mock_port.find_by_name.return_value = prompt
    service = PromptService(mock_port)

    service.delete("p1")
    mock_port.delete.assert_called_once_with("p1")


def test_prompt_service_delete_system_prompt(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    prompt = Prompt(
        name="p1", content="c1", prompt_type=PromptType.CUSTOM, is_system=True
    )
    mock_port.find_by_name.return_value = prompt
    service = PromptService(mock_port)

    with pytest.raises(
        PromptNotEditableError, match="System prompt 'p1' cannot be deleted"
    ):
        service.delete("p1")


def test_prompt_service_copy_success(mocker) -> None:
    mock_port = mocker.Mock(spec=PromptPort)
    source = Prompt(
        name="src",
        content="src_content",
        prompt_type=PromptType.COMMIT_NAME,
        is_system=True,
    )
    mock_port.find_by_name.side_effect = (
        lambda name: source if name == "src" else None
    )
    service = PromptService(mock_port)

    result = service.copy("src", "dest")
    assert result.name == "dest"
    assert result.content == "src_content"
    assert result.prompt_type == PromptType.COMMIT_NAME
    assert not result.is_system
    mock_port.save.assert_called_once_with(result)
