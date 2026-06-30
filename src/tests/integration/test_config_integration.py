import pytest
import tomli_w

from commit_builder.domain.exceptions import ConfigurationError
from commit_builder.infrastructure.adapters.toml_config_adapter import (
    MIGRATIONS,
    TomlConfigAdapter,
)


def test_config_adapter_workflow(tmp_path) -> None:
    config_file = tmp_path / "config.toml"
    adapter = TomlConfigAdapter(config_file=config_file)

    data = adapter.load()
    assert data["general"]["version"] == "0.2.1"
    assert data["general"]["config_version"] == 1
    assert config_file.exists()

    data["general"]["default_provider"] = "openai"
    data["providers"]["openai"] = {
        "model": "gpt-4o",
        "key_ref": "commit-builder/openai",
        "is_default": True,
    }
    adapter.save(data)

    data_loaded = adapter.load()
    assert data_loaded["general"]["default_provider"] == "openai"
    assert data_loaded["providers"]["openai"]["model"] == "gpt-4o"


def test_config_adapter_invalid_schema(tmp_path) -> None:
    config_file = tmp_path / "config.toml"
    config_file.write_text("invalid=toml=data")
    adapter = TomlConfigAdapter(config_file=config_file)
    with pytest.raises(ConfigurationError, match="Failed to parse config file"):
        adapter.load()

    config_file.write_text("general = 'string_instead_of_dict'")
    with pytest.raises(ConfigurationError, match="Invalid configuration schema"):
        adapter.load()


def test_config_adapter_backup(tmp_path) -> None:
    config_file = tmp_path / "config.toml"
    adapter = TomlConfigAdapter(config_file=config_file)
    adapter.load()

    adapter.backup()
    backups = list(tmp_path.glob("config.toml.bak.*"))
    assert len(backups) == 1


def test_config_adapter_migration(tmp_path, mocker) -> None:
    config_file = tmp_path / "config.toml"

    old_data = {
        "general": {
            "version": "0.2.1",
            "config_version": 1,
            "default_provider": "openai",
        },
        "providers": {},
    }
    config_file.write_text(tomli_w.dumps(old_data))

    def mock_migration_v1_v2(data: dict) -> dict:
        data["general"]["log_level"] = "DEBUG"
        return data

    MIGRATIONS[1] = mock_migration_v1_v2

    from commit_builder.config.settings import AppConfig

    original_app_config = AppConfig

    def side_effect(*args, **kwargs):
        if not args and not kwargs:
            inst = original_app_config()
            inst.general.config_version = 2
            return inst
        return original_app_config(*args, **kwargs)

    mocker.patch(
        "commit_builder.infrastructure.adapters.toml_config_adapter.AppConfig",
        side_effect=side_effect,
    )



    adapter = TomlConfigAdapter(config_file=config_file)
    data = adapter.load()

    assert data["general"]["config_version"] == 2
    assert data["general"]["log_level"] == "DEBUG"

    MIGRATIONS.pop(1, None)
