import pytest

from commit_builder.domain.exceptions import (
    ProviderAlreadyExistsError,
    ProviderNotFoundError,
)
from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.domain.services.provider_service import ProviderService


def test_provider_service_list_all(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {
        "providers": {
            "openai": {
                "model": "gpt-4o",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            },
            "gemini": {
                "model": "gemini-2.5-pro",
                "key_ref": "commit-builder/gemini",
                "is_default": False,
            },
        }
    }
    service = ProviderService(mock_config_port, mock_secret_port)

    result = service.list_all()
    assert len(result) == 2
    assert result[0].name == "openai"
    assert result[0].is_default
    assert result[1].name == "gemini"
    assert not result[1].is_default


def test_provider_service_add_success(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {
                "model": "gpt-4o",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            }
        }
    }
    service = ProviderService(mock_config_port, mock_secret_port)

    result = service.add("gemini", "gemini-2.5-pro", "key-xyz", is_default=False)
    assert result.name == "gemini"
    assert result.model == "gemini-2.5-pro"
    assert result.key_ref == "commit-builder/gemini"
    assert not result.is_default

    mock_secret_port.store.assert_called_once_with(
        "commit-builder", "gemini", "key-xyz"
    )
    mock_config_port.save.assert_called_once()


def test_provider_service_add_already_exists(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {
        "providers": {
            "openai": {
                "model": "gpt-4o",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            }
        }
    }
    service = ProviderService(mock_config_port, mock_secret_port)

    with pytest.raises(
        ProviderAlreadyExistsError, match="Provider 'openai' already exists"
    ):
        service.add("openai", "gpt-4o", "key-xyz")


def test_provider_service_remove_success(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {
                "model": "gpt-4o",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            },
            "gemini": {
                "model": "gemini-2.5-pro",
                "key_ref": "commit-builder/gemini",
                "is_default": False,
            },
        }
    }
    service = ProviderService(mock_config_port, mock_secret_port)

    service.remove("openai")
    mock_secret_port.delete.assert_called_once_with("commit-builder", "openai")
    mock_config_port.save.assert_called_once()


def test_provider_service_remove_success_no_delete_key(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {
                "model": "gpt-4o",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            }
        }
    }
    service = ProviderService(mock_config_port, mock_secret_port)

    service.remove("openai", delete_key=False)
    mock_secret_port.delete.assert_not_called()
    mock_config_port.save.assert_called_once()


def test_provider_service_remove_not_found(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {"providers": {}}
    service = ProviderService(mock_config_port, mock_secret_port)

    with pytest.raises(ProviderNotFoundError, match="Provider 'openai' not found"):
        service.remove("openai")


def test_provider_service_update_success(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {
        "providers": {
            "openai": {
                "model": "gpt-4o",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            }
        }
    }
    service = ProviderService(mock_config_port, mock_secret_port)

    result = service.update("openai", model="gpt-4o-mini", api_key="new-key")
    assert result.model == "gpt-4o-mini"
    mock_secret_port.store.assert_called_once_with(
        "commit-builder", "openai", "new-key"
    )
    mock_config_port.save.assert_called_once()


def test_provider_service_get_default_success(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {
                "model": "gpt-4o",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            }
        }
    }
    service = ProviderService(mock_config_port, mock_secret_port)

    result = service.get_default()
    assert result.name == "openai"


def test_provider_service_get_default_not_set(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    mock_config_port.load.return_value = {"general": {}, "providers": {}}
    service = ProviderService(mock_config_port, mock_secret_port)

    with pytest.raises(ProviderNotFoundError, match="Default provider not set"):
        service.get_default()


def test_provider_service_set_default_success(mocker) -> None:
    mock_config_port = mocker.Mock(spec=ConfigPort)
    mock_secret_port = mocker.Mock(spec=SecretPort)
    config = {
        "general": {"default_provider": "openai"},
        "providers": {
            "openai": {
                "model": "gpt-4o",
                "key_ref": "commit-builder/openai",
                "is_default": True,
            },
            "gemini": {
                "model": "gemini-2.5-pro",
                "key_ref": "commit-builder/gemini",
                "is_default": False,
            },
        }
    }
    mock_config_port.load.return_value = config
    service = ProviderService(mock_config_port, mock_secret_port)

    service.set_default("gemini")
    assert config["general"]["default_provider"] == "gemini"
    assert not config["providers"]["openai"]["is_default"]
    assert config["providers"]["gemini"]["is_default"]
    mock_config_port.save.assert_called_once()
