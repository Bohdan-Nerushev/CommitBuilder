import pytest

from commit_builder.domain.entities.provider import Provider


def test_provider_creation() -> None:
    provider = Provider(name="openai", model="gpt-4o", key_ref="ref")
    assert provider.name == "openai"
    assert provider.model == "gpt-4o"
    assert provider.key_ref == "ref"
    assert not provider.is_default


def test_provider_validation() -> None:
    with pytest.raises(ValueError, match="Provider name cannot be empty"):
        Provider(name="", model="gpt-4o", key_ref="ref")

    with pytest.raises(ValueError, match="Provider model cannot be empty"):
        Provider(name="openai", model="", key_ref="ref")
