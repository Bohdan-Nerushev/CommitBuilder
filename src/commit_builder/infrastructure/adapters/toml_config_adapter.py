import datetime
import shutil
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import tomli_w

from commit_builder.config.defaults import CONFIG_FILE
from commit_builder.config.settings import AppConfig
from commit_builder.domain.exceptions import ConfigurationError
from commit_builder.domain.ports.config_port import ConfigPort

MigrationFunc = Callable[[dict[str, Any]], dict[str, Any]]
MIGRATIONS: dict[int, MigrationFunc] = {}


class TomlConfigAdapter:
    def __init__(self, config_file: Path | None = None) -> None:
        self._config_file = config_file or CONFIG_FILE
        self._config_dir = self._config_file.parent

    def load(self) -> dict[str, Any]:
        if not self._config_file.exists():
            self._init_default_config()

        data = self._read_config_file()
        data = self._handle_migration(data)
        return self._validate_and_dump(data)

    def save(self, data: dict[str, Any]) -> None:
        self._validate_schema(data)
        self._config_dir.mkdir(parents=True, exist_ok=True)
        self._write_config_file(data)

    def backup(self) -> None:
        if not self._config_file.exists():
            return
        timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        backup_file = self._config_file.with_name(
            f"{self._config_file.name}.bak.{timestamp}"
        )
        self._copy_backup(backup_file)

    def _read_config_file(self) -> dict[str, Any]:
        try:
            with open(self._config_file, "rb") as f:
                return tomllib.load(f)
        except Exception as exc:
            raise ConfigurationError(
                f"Failed to parse config file: {self._config_file}"
            ) from exc

    def _handle_migration(self, data: dict[str, Any]) -> dict[str, Any]:
        general = data.get("general")
        current_version = 1
        if isinstance(general, dict):
            current_version = general.get("config_version", 1)

        target_version = AppConfig().general.config_version

        if current_version < target_version:
            self.backup()
            data = self._migrate(data, current_version, target_version)
            self.save(data)
        return data

    def _validate_and_dump(self, data: dict[str, Any]) -> dict[str, Any]:
        try:
            config_obj = AppConfig(**data)
            return config_obj.model_dump()
        except Exception as exc:
            raise ConfigurationError(
                f"Invalid configuration schema: {exc}"
            ) from exc

    def _validate_schema(self, data: dict[str, Any]) -> None:
        try:
            AppConfig(**data)
        except Exception as exc:
            raise ConfigurationError(
                f"Failed to validate config data before saving: {exc}"
            ) from exc

    def _write_config_file(self, data: dict[str, Any]) -> None:
        try:
            toml_str = tomli_w.dumps(data)
            self._config_file.write_text(toml_str, encoding="utf-8")
        except Exception as exc:
            raise ConfigurationError(
                f"Failed to write config file: {self._config_file}"
            ) from exc

    def _copy_backup(self, backup_file: Path) -> None:
        try:
            shutil.copy2(self._config_file, backup_file)
        except Exception as exc:
            raise ConfigurationError(
                f"Failed to backup configuration: {exc}"
            ) from exc

    def _init_default_config(self) -> None:
        default_data = AppConfig().model_dump()
        self.save(default_data)

    def _migrate(
        self, data: dict[str, Any], current: int, target: int
    ) -> dict[str, Any]:
        for version in range(current, target):
            migration_fn = MIGRATIONS.get(version)
            if migration_fn:
                data = migration_fn(data)
                data.setdefault("general", {})["config_version"] = version + 1
        return data


# Ensure protocol compliance
_config_port_compliance: ConfigPort = TomlConfigAdapter()
