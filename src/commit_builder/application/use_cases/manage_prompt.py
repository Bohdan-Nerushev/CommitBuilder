from collections.abc import Callable
from dataclasses import dataclass

from commit_builder.domain.entities.prompt import Prompt
from commit_builder.domain.ports.prompt_port import PromptPort
from commit_builder.domain.services.prompt_service import PromptService


@dataclass(frozen=True)
class ManagePromptRequest:
    action: str  # "list", "show", "create", "edit", "delete", "copy"
    name: str | None = None
    content: str | None = None
    prompt_type: str | None = None
    dest_name: str | None = None


class ManagePromptUseCase:
    def __init__(self, prompt_port: PromptPort) -> None:
        self._prompt_service = PromptService(prompt_port)
        self._handlers: dict[
            str,
            Callable[[ManagePromptRequest], Prompt | list[Prompt] | None],
        ] = {
            "list": self._handle_list,
            "show": self._handle_show,
            "create": self._handle_create,
            "edit": self._handle_edit,
            "delete": self._handle_delete,
            "copy": self._handle_copy,
        }

    def execute(
        self, request: ManagePromptRequest
    ) -> Prompt | list[Prompt] | None:
        handler = self._handlers.get(request.action)
        if not handler:
            raise ValueError(f"Unknown action: {request.action}")
        return handler(request)

    def _handle_list(
        self, request: ManagePromptRequest
    ) -> Prompt | list[Prompt] | None:
        return self._prompt_service.list_all()

    def _handle_show(
        self, request: ManagePromptRequest
    ) -> Prompt | list[Prompt] | None:
        if not request.name:
            raise ValueError("Prompt name is required")
        return self._prompt_service.show(request.name)

    def _handle_create(
        self, request: ManagePromptRequest
    ) -> Prompt | list[Prompt] | None:
        if (
            not request.name
            or request.content is None
            or not request.prompt_type
        ):
            raise ValueError(
                "Missing name, content, or prompt_type for create action"
            )
        from commit_builder.domain.entities.prompt import PromptType

        p_type = PromptType(request.prompt_type.upper())
        return self._prompt_service.create(
            request.name, request.content, p_type
        )

    def _handle_edit(
        self, request: ManagePromptRequest
    ) -> Prompt | list[Prompt] | None:
        if not request.name or request.content is None:
            raise ValueError("Missing name or content for edit action")
        return self._prompt_service.edit(request.name, request.content)

    def _handle_delete(
        self, request: ManagePromptRequest
    ) -> Prompt | list[Prompt] | None:
        if not request.name:
            raise ValueError("Prompt name is required")
        self._prompt_service.delete(request.name)
        return None

    def _handle_copy(
        self, request: ManagePromptRequest
    ) -> Prompt | list[Prompt] | None:
        if not request.name or not request.dest_name:
            raise ValueError(
                "Source name and destination name are required for copy action"
            )
        return self._prompt_service.copy(request.name, request.dest_name)
class_names = ["ManagePromptRequest", "ManagePromptUseCase"]
