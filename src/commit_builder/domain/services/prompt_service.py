from __future__ import annotations

from commit_builder.domain.entities.prompt import Prompt, PromptType
from commit_builder.domain.exceptions import (
    CommitBuilderError,
    PromptNotEditableError,
    PromptNotFoundError,
)
from commit_builder.domain.ports.prompt_port import PromptPort


class PromptService:
    def __init__(self, prompt_port: PromptPort) -> None:
        self._prompt_port = prompt_port

    def list_all(self) -> list[Prompt]:
        return self._prompt_port.list_all()

    def show(self, name: str) -> Prompt:
        prompt = self._prompt_port.find_by_name(name)
        if not prompt:
            raise PromptNotFoundError(f"Prompt '{name}' not found")
        return prompt

    def create(self, name: str, content: str, prompt_type: PromptType) -> Prompt:
        existing = self._prompt_port.find_by_name(name)
        if existing:
            raise CommitBuilderError(f"Prompt '{name}' already exists")
        prompt = Prompt(name=name, content=content, prompt_type=prompt_type)
        self._prompt_port.save(prompt)
        return prompt

    def edit(self, name: str, content: str) -> Prompt:
        prompt = self.show(name)
        if not prompt.is_editable():
            raise PromptNotEditableError(f"System prompt '{name}' cannot be edited")
        prompt.content = content
        self._prompt_port.save(prompt)
        return prompt

    def delete(self, name: str) -> None:
        prompt = self.show(name)
        if not prompt.is_editable():
            raise PromptNotEditableError(f"System prompt '{name}' cannot be deleted")
        self._prompt_port.delete(name)

    def copy(self, source_name: str, dest_name: str) -> Prompt:
        source = self.show(source_name)
        existing = self._prompt_port.find_by_name(dest_name)
        if existing:
            raise CommitBuilderError(f"Prompt '{dest_name}' already exists")
        dest_prompt = Prompt(
            name=dest_name,
            content=source.content,
            prompt_type=source.prompt_type,
            is_system=False,
            is_active=True,
        )
        self._prompt_port.save(dest_prompt)
        return dest_prompt
