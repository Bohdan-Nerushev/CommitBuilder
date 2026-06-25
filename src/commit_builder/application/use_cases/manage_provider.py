from collections.abc import Callable
from dataclasses import dataclass

from commit_builder.domain.entities.provider import Provider
from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.domain.services.provider_service import ProviderService


@dataclass(frozen=True)
class ManageProviderRequest:
    action: str  # "add", "remove", "update", "list", "select", "get_default"
    name: str | None = None
    model: str | None = None
    api_key: str | None = None
    is_default: bool = False
    delete_key: bool = True


class ManageProviderUseCase:
    def __init__(
        self,
        config_port: ConfigPort,
        secret_port: SecretPort,
    ) -> None:
        self._provider_service = ProviderService(config_port, secret_port)
        self._handlers: dict[
            str,
            Callable[
                [ManageProviderRequest],
                Provider | list[Provider] | None,
            ],
        ] = {
            "add": self._handle_add,
            "remove": self._handle_remove,
            "update": self._handle_update,
            "list": self._handle_list,
            "select": self._handle_select,
            "get_default": self._handle_get_default,
        }

    def execute(
        self, request: ManageProviderRequest
    ) -> Provider | list[Provider] | None:
        handler = self._handlers.get(request.action)
        if not handler:
            raise ValueError(f"Unknown action: {request.action}")
        return handler(request)

    def _handle_add(
        self, request: ManageProviderRequest
    ) -> Provider | list[Provider] | None:
        if not request.name or not request.model or not request.api_key:
            raise ValueError("Missing required fields for add action")
        return self._provider_service.add(
            request.name, request.model, request.api_key, request.is_default
        )

    def _handle_remove(
        self, request: ManageProviderRequest
    ) -> Provider | list[Provider] | None:
        if not request.name:
            raise ValueError("Missing provider name")
        self._provider_service.remove(request.name, delete_key=request.delete_key)
        return None

    def _handle_update(
        self, request: ManageProviderRequest
    ) -> Provider | list[Provider] | None:
        if not request.name:
            raise ValueError("Missing provider name")
        return self._provider_service.update(
            request.name, request.model, request.api_key
        )

    def _handle_list(
        self, request: ManageProviderRequest
    ) -> Provider | list[Provider] | None:
        return self._provider_service.list_all()

    def _handle_select(
        self, request: ManageProviderRequest
    ) -> Provider | list[Provider] | None:
        if not request.name:
            raise ValueError("Missing provider name")
        self._provider_service.set_default(request.name)
        return None

    def _handle_get_default(
        self, request: ManageProviderRequest
    ) -> Provider | list[Provider] | None:
        return self._provider_service.get_default()
class_names = ["ManageProviderRequest", "ManageProviderUseCase"]
