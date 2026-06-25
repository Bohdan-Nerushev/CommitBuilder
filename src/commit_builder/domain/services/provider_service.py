from __future__ import annotations

from typing import Any

from commit_builder.domain.entities.provider import Provider
from commit_builder.domain.exceptions import (
    ProviderAlreadyExistsError,
    ProviderNotFoundError,
)
from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.secret_port import SecretPort


class ProviderService:
    def __init__(self, config_port: ConfigPort, secret_port: SecretPort) -> None:
        self._config_port = config_port
        self._secret_port = secret_port

    def add(self, name: str, model: str, api_key: str, is_default: bool = False) -> Provider:
        config = self._config_port.load()
        providers_dict = config.setdefault("providers", {})
        if name in providers_dict:
            raise ProviderAlreadyExistsError(f"Provider '{name}' already exists")

        key_ref = f"commit-builder/{name}"
        self._secret_port.store("commit-builder", name, api_key)

        providers_dict[name] = {
            "model": model,
            "key_ref": key_ref,
            "is_default": is_default,
        }

        self._set_default_if_needed(config, name, is_default)
        self._config_port.save(config)
        return Provider(name=name, model=model, key_ref=key_ref, is_default=is_default)

    def remove(self, name: str, delete_key: bool = True) -> None:
        config = self._config_port.load()
        providers_dict = config.get("providers", {})
        if name not in providers_dict:
            raise ProviderNotFoundError(f"Provider '{name}' not found")

        del providers_dict[name]
        if delete_key:
            self._secret_port.delete("commit-builder", name)

        self._handle_removed_default(config, name)
        self._config_port.save(config)

    def update(self, name: str, model: str | None = None, api_key: str | None = None) -> Provider:
        config = self._config_port.load()
        providers_dict = config.get("providers", {})
        if name not in providers_dict:
            raise ProviderNotFoundError(f"Provider '{name}' not found")

        self._apply_updates(name, providers_dict[name], model, api_key)
        self._config_port.save(config)

        provider_data = providers_dict[name]
        return Provider(
            name=name,
            model=provider_data.get("model", ""),
            key_ref=provider_data.get("key_ref", ""),
            is_default=provider_data.get("is_default", False),
        )

    def list_all(self) -> list[Provider]:
        config = self._config_port.load()
        providers_dict = config.get("providers", {})
        return [
            Provider(
                name=name,
                model=data.get("model", ""),
                key_ref=data.get("key_ref", ""),
                is_default=data.get("is_default", False),
            )
            for name, data in providers_dict.items()
        ]

    def get_default(self) -> Provider:
        config = self._config_port.load()
        default_name = config.get("general", {}).get("default_provider")
        if not default_name:
            raise ProviderNotFoundError("Default provider not set")
        provider = self.find_by_name(default_name)
        if not provider:
            raise ProviderNotFoundError(f"Default provider '{default_name}' not found")
        return provider

    def set_default(self, name: str) -> None:
        config = self._config_port.load()
        providers_dict = config.setdefault("providers", {})
        if name not in providers_dict:
            raise ProviderNotFoundError(f"Provider '{name}' not found")

        config.setdefault("general", {})["default_provider"] = name
        for provider_name, provider_data in providers_dict.items():
            provider_data["is_default"] = (provider_name == name)

        self._config_port.save(config)

    def find_by_name(self, name: str) -> Provider | None:
        config = self._config_port.load()
        providers_dict = config.get("providers", {})
        if name not in providers_dict:
            return None
        data = providers_dict[name]
        return Provider(
            name=name,
            model=data.get("model", ""),
            key_ref=data.get("key_ref", ""),
            is_default=data.get("is_default", False),
        )

    def _set_default_if_needed(self, config: dict[str, Any], name: str, is_default: bool) -> None:
        has_no_default = not config.get("general", {}).get("default_provider")
        if is_default or has_no_default:
            self._update_default_provider(config, name)

    def _update_default_provider(self, config: dict[str, Any], name: str) -> None:
        config.setdefault("general", {})["default_provider"] = name
        for provider_name, provider_data in config.get("providers", {}).items():
            provider_data["is_default"] = (provider_name == name)

    def _handle_removed_default(self, config: dict[str, Any], name: str) -> None:
        general_section = config.get("general", {})
        if general_section.get("default_provider") == name:
            general_section["default_provider"] = ""
            providers_dict = config.get("providers", {})
            if providers_dict:
                first_provider = next(iter(providers_dict))
                self._update_default_provider(config, first_provider)

    def _apply_updates(self, name: str, data: dict[str, Any], model: str | None, api_key: str | None) -> None:
        if model is not None:
            data["model"] = model
        if api_key is not None:
            self._secret_port.store("commit-builder", name, api_key)
