from pathlib import Path

import pytest
import tomli_w

from commit_builder.domain.entities.prompt import Prompt, PromptType
from commit_builder.domain.exceptions import PromptNotEditableError
from commit_builder.infrastructure.adapters.toml_prompt_adapter import (
    TomlPromptAdapter,
)


@pytest.fixture
def temp_prompts_dirs(tmp_path: Path) -> tuple[Path, Path]:
    system_dir = tmp_path / "system"
    user_dir = tmp_path / "user"
    system_dir.mkdir()
    user_dir.mkdir()

    sys_prompt = {
        "prompt": {
            "name": "commit_naming",
            "type": "COMMIT_NAME",
            "content": "System content here",
            "is_active": True,
        }
    }
    (system_dir / "commit_naming.toml").write_text(tomli_w.dumps(sys_prompt))
    return system_dir, user_dir


def test_system_prompt_readable(
    temp_prompts_dirs: tuple[Path, Path],
) -> None:
    sys_dir, usr_dir = temp_prompts_dirs
    adapter = TomlPromptAdapter(system_dir=sys_dir, user_dir=usr_dir)

    prompt = adapter.find_by_name("commit_naming")
    assert prompt is not None
    assert prompt.name == "commit_naming"
    assert prompt.content == "System content here"
    assert prompt.is_system is True
    assert prompt.prompt_type == PromptType.COMMIT_NAME

    all_prompts = adapter.list_all()
    assert len(all_prompts) == 1
    assert all_prompts[0].name == "commit_naming"


def test_delete_system_prompt_raises_error(
    temp_prompts_dirs: tuple[Path, Path],
) -> None:
    sys_dir, usr_dir = temp_prompts_dirs
    adapter = TomlPromptAdapter(system_dir=sys_dir, user_dir=usr_dir)

    with pytest.raises(PromptNotEditableError):
        adapter.delete("commit_naming")

    prompt = adapter.find_by_name("commit_naming")
    assert prompt is not None
    with pytest.raises(PromptNotEditableError):
        adapter.save(prompt)


def test_user_prompt_crud(temp_prompts_dirs: tuple[Path, Path]) -> None:
    sys_dir, usr_dir = temp_prompts_dirs
    adapter = TomlPromptAdapter(system_dir=sys_dir, user_dir=usr_dir)

    new_prompt = Prompt(
        name="custom_review",
        content="Review java code",
        prompt_type=PromptType.CUSTOM,
        is_system=False,
    )
    adapter.save(new_prompt)

    assert (usr_dir / "custom_review.toml").exists()

    retrieved = adapter.find_by_name("custom_review")
    assert retrieved is not None
    assert retrieved.name == "custom_review"
    assert retrieved.content == "Review java code"
    assert retrieved.is_system is False
    assert retrieved.prompt_type == PromptType.CUSTOM

    all_prompts = adapter.list_all()
    assert len(all_prompts) == 2
    names = {p.name for p in all_prompts}
    assert "commit_naming" in names
    assert "custom_review" in names

    retrieved.content = "New java content"
    adapter.save(retrieved)
    updated = adapter.find_by_name("custom_review")
    assert updated is not None
    assert updated.content == "New java content"

    adapter.delete("custom_review")
    assert adapter.find_by_name("custom_review") is None
    assert not (usr_dir / "custom_review.toml").exists()
