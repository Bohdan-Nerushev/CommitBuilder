import tomli_w

from commit_builder.infrastructure.adapters.toml_config_adapter import (
    MIGRATIONS,
    TomlConfigAdapter,
)


def test_load_creates_default_config_if_not_exists(tmp_path) -> None:
    config_file = tmp_path / "config.toml"
    adapter = TomlConfigAdapter(config_file=config_file)

    data = adapter.load()
    assert data["general"]["version"] == "0.2.3"
    assert data["general"]["config_version"] == 1
    assert config_file.exists()


def test_save_and_load_roundtrip(tmp_path) -> None:
    config_file = tmp_path / "config.toml"
    adapter = TomlConfigAdapter(config_file=config_file)

    data = adapter.load()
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


def test_migration_v1_to_v2(tmp_path, mocker) -> None:
    config_file = tmp_path / "config.toml"

    old_data = {
        "general": {
            "version": "0.2.3",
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
