from commit_builder.domain.entities.prompt import Prompt, PromptType


def test_prompt_creation() -> None:
    prompt = Prompt(
        name="custom",
        content="Write code",
        prompt_type=PromptType.CUSTOM,
        is_system=False,
    )
    assert prompt.name == "custom"
    assert prompt.content == "Write code"
    assert prompt.prompt_type == PromptType.CUSTOM
    assert not prompt.is_system
    assert prompt.is_active
    assert prompt.is_editable()


def test_prompt_system_not_editable() -> None:
    prompt = Prompt(
        name="commit_naming",
        content="System prompt",
        prompt_type=PromptType.COMMIT_NAME,
        is_system=True,
    )
    assert not prompt.is_editable()
