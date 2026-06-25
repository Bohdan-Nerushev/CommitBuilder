import tomllib
from pathlib import Path

import tomli_w

from commit_builder.config.defaults import PROMPTS_DIR
from commit_builder.domain.entities.prompt import Prompt, PromptType
from commit_builder.domain.exceptions import (
    PromptNotEditableError,
    PromptNotFoundError,
)
from commit_builder.domain.ports.prompt_port import PromptPort


class TomlPromptAdapter:
    def __init__(
        self,
        system_dir: Path | None = None,
        user_dir: Path | None = None,
    ) -> None:
        self._system_dir = system_dir or (
            Path(__file__).parent.parent.parent / "default_prompts"
        )
        self._user_dir = user_dir or PROMPTS_DIR

    def list_all(self) -> list[Prompt]:
        prompts: dict[str, Prompt] = {}
        self._load_dir(self._system_dir, is_system=True, out=prompts)
        self._load_dir(self._user_dir, is_system=False, out=prompts)
        return list(prompts.values())

    def find_by_name(self, name: str) -> Prompt | None:
        system_path = self._system_dir / f"{name}.toml"
        if system_path.exists():
            return self._load_from_file(system_path, is_system=True)

        user_path = self._user_dir / f"{name}.toml"
        if user_path.exists():
            return self._load_from_file(user_path, is_system=False)

        return None

    def save(self, prompt: Prompt) -> None:
        if not prompt.is_editable():
            raise PromptNotEditableError(
                f"System prompts are read-only: {prompt.name}"
            )

        self._user_dir.mkdir(parents=True, exist_ok=True)
        dest_path = self._user_dir / f"{prompt.name}.toml"

        data = {
            "prompt": {
                "name": prompt.name,
                "type": prompt.prompt_type.value,
                "content": prompt.content,
                "is_active": prompt.is_active,
            }
        }
        dest_path.write_text(tomli_w.dumps(data), encoding="utf-8")

    def delete(self, name: str) -> None:
        prompt = self.find_by_name(name)
        self._validate_for_deletion(prompt, name)

        dest_path = self._user_dir / f"{name}.toml"
        self._remove_file_if_exists(dest_path)

    def _load_from_file(self, path: Path, is_system: bool) -> Prompt | None:
        try:
            with open(path, "rb") as f:
                data = tomllib.load(f)
            prompt_data = data.get("prompt", {})
            return Prompt(
                name=prompt_data["name"],
                content=prompt_data["content"],
                prompt_type=PromptType(prompt_data["type"]),
                is_system=is_system,
                is_active=prompt_data.get("is_active", True),
            )
        except Exception:
            return None

    def _load_dir(
        self, directory: Path, is_system: bool, out: dict[str, Prompt]
    ) -> None:
        if not directory.exists():
            return
        for path in directory.glob("*.toml"):
            self._load_and_add(path, is_system, out)

    def _load_and_add(
        self, path: Path, is_system: bool, out: dict[str, Prompt]
    ) -> None:
        prompt = self._load_from_file(path, is_system=is_system)
        if not prompt:
            return
        if prompt.name not in out:
            out[prompt.name] = prompt

    def _validate_for_deletion(self, prompt: Prompt | None, name: str) -> None:
        if not prompt:
            raise PromptNotFoundError(f"Prompt not found: {name}")
        if not prompt.is_editable():
            raise PromptNotEditableError(
                f"System prompts cannot be deleted: {name}"
            )

    def _remove_file_if_exists(self, path: Path) -> None:
        if path.exists():
            path.unlink()


# Ensure protocol compliance
_prompt_port_compliance: PromptPort = TomlPromptAdapter()
