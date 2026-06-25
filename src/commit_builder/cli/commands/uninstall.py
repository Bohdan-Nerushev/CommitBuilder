import shutil
import subprocess
from pathlib import Path

import typer

from commit_builder.cli.formatters import print_error
from commit_builder.config.defaults import CONFIG_DIR, LOGS_DIR
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.infrastructure.factories import AdapterFactory


class AppUninstaller:
    def __init__(self, install_dir: Path, config_dir: Path, logs_dir: Path) -> None:
        self.install_dir = install_dir
        self.config_dir = config_dir
        self.logs_dir = logs_dir
        self.sudo_path = shutil.which("sudo") or "sudo"
        self.rm_path = shutil.which("rm") or "rm"

    def remove_symlinks(self) -> None:
        typer.secho("🔗 Removing symlinks...", fg="cyan")
        subprocess.run(  # noqa: S603
            [self.sudo_path, self.rm_path, "-f", "/usr/local/bin/commit-builder", "/usr/local/bin/cb"],
            check=True,
        )

    def remove_install_dir(self) -> None:
        if not self.install_dir.exists():
            return
        typer.secho(f"🗑️ Removing application files from {self.install_dir}...", fg="cyan")
        subprocess.run(  # noqa: S603
            [self.sudo_path, self.rm_path, "-rf", str(self.install_dir)],
            check=True,
        )

    def remove_config_dir(self) -> None:
        if not self.config_dir.exists():
            return
        if not typer.confirm(f"Do you want to delete user configuration at {self.config_dir}?"):
            return
        shutil.rmtree(self.config_dir)
        typer.secho("✅ Configuration deleted successfully.", fg="green", bold=True)

    def remove_logs_dir(self) -> None:
        parent_dir = self.logs_dir.parent
        if not parent_dir.exists():
            return
        if not typer.confirm(f"Do you want to delete logs at {parent_dir}?"):
            return
        shutil.rmtree(parent_dir)
        typer.secho("✅ Logs deleted successfully.", fg="green", bold=True)

    def _get_provider_names(self) -> list[str]:
        try:
            factory = AdapterFactory()
            config_port = factory.create_config_port()
            config = config_port.load()
            return list(config.get("providers", {}).keys())
        except Exception:
            return []

    def _delete_single_key(self, secret_port: SecretPort, name: str) -> None:
        try:
            secret_port.delete("commit-builder", name)
            typer.secho(f"🔑 Deleted API key for '{name}' from secure store.", fg="green")
        except Exception as e:
            typer.secho(f"⚠️ Warning: failed to delete key for '{name}': {e}", fg="yellow")

    def _delete_provider_keys(self, providers: list[str]) -> None:
        secret_port = AdapterFactory().create_secret_port()
        for name in providers:
            self._delete_single_key(secret_port, name)

    def remove_keys(self) -> None:
        providers = self._get_provider_names()
        if not providers:
            return
        if not typer.confirm("Do you want to delete the API keys from the secure key store?"):
            return
        self._delete_provider_keys(providers)


def _get_install_dir() -> Path:
    current = Path(__file__).resolve()
    possible_roots = [
        current.parent,
        current.parent.parent,
        current.parent.parent.parent,
        current.parent.parent.parent.parent,
        current.parent.parent.parent.parent.parent,
    ]
    for root in possible_roots:
        if (root / "pyproject.toml").exists():
            return root
    return Path("/opt/commit-builder")


def uninstall_command() -> None:
    typer.secho("=========================================", fg="red")
    typer.secho("   🗑️  CommitBuilder Uninstall Tool", fg="red", bold=True)
    typer.secho("=========================================", fg="red")

    if not typer.confirm("Are you sure you want to uninstall CommitBuilder?"):
        typer.secho("🛑 Aborted.", fg="yellow")
        return

    try:
        install_dir = _get_install_dir()
        uninstaller = AppUninstaller(install_dir, CONFIG_DIR, LOGS_DIR)
        uninstaller.remove_keys()
        uninstaller.remove_symlinks()
        uninstaller.remove_install_dir()
        uninstaller.remove_config_dir()
        uninstaller.remove_logs_dir()
        typer.secho("🎉 CommitBuilder successfully uninstalled from your system.", fg="green", bold=True)
    except Exception as e:
        print_error(f"Uninstall failed: {e}")
        raise typer.Exit(code=1) from e
