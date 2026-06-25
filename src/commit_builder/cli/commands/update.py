from __future__ import annotations

import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

import typer

from commit_builder.cli.formatters import print_error
from commit_builder.config.defaults import CONFIG_FILE
from commit_builder.infrastructure.factories import AdapterFactory

if TYPE_CHECKING:
    from commit_builder.domain.ports.config_port import ConfigPort


class AppUpdater:
    def __init__(self, install_dir: Path, config_file: Path) -> None:
        self.install_dir = install_dir
        self.config_file = config_file
        self.git_path = shutil.which("git") or "git"
        self.poetry_path = shutil.which("poetry") or "poetry"

    def backup_config(self) -> None:
        if not self.config_file.exists():
            return
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        backup_path = self.config_file.with_name(f"config.toml.bak.{timestamp}")
        shutil.copy2(self.config_file, backup_path)
        typer.secho(f"📂 [Backup] Configuration backed up to {backup_path.name}.", fg="green", bold=True)

    def check_git_repository(self) -> None:
        if not (self.install_dir / ".git").is_dir():
            print_error(f"Error: {self.install_dir} is not a git repository. Cannot update via git.")
            raise typer.Exit(code=1)

    def fetch_tags(self) -> None:
        typer.secho("🏷️ Fetching git tags...", fg="cyan")
        subprocess.run(  # noqa: S603
            [self.git_path, "fetch", "--tags", "--prune"],
            cwd=self.install_dir,
            check=True,
            capture_output=True,
        )

    def resolve_latest_tag(self) -> str:
        rev_list = self._get_latest_tag_rev()
        if not rev_list:
            return self._get_origin_default_branch()
        return self._describe_tag(rev_list)

    def _get_latest_tag_rev(self) -> str:
        try:
            res = subprocess.run(  # noqa: S603
                [self.git_path, "rev-list", "--tags", "--max-count=1"],
                cwd=self.install_dir,
                text=True,
                capture_output=True,
                check=True,
            )
            return res.stdout.strip()
        except subprocess.CalledProcessError:
            return ""

    def _describe_tag(self, rev: str) -> str:
        try:
            res = subprocess.run(  # noqa: S603
                [self.git_path, "describe", "--tags", rev],
                cwd=self.install_dir,
                text=True,
                capture_output=True,
                check=True,
            )
            return res.stdout.strip()
        except subprocess.CalledProcessError:
            return self._get_origin_default_branch()

    def _get_origin_default_branch(self) -> str:
        typer.secho("⚠️ No tags found. Pulling latest code...", fg="yellow")
        try:
            res = subprocess.run(  # noqa: S603
                [self.git_path, "symbolic-ref", "refs/remotes/origin/HEAD"],
                cwd=self.install_dir,
                text=True,
                capture_output=True,
                check=True,
            )
            default_branch = res.stdout.strip().replace("refs/remotes/origin/", "")
            return f"origin/{default_branch}"
        except subprocess.CalledProcessError:
            return "origin/master"

    def checkout_target(self, target: str) -> None:
        typer.secho(f"🔀 Checking out {target}...", fg="cyan")
        subprocess.run(  # noqa: S603
            [self.git_path, "checkout", target],
            cwd=self.install_dir,
            check=True,
            capture_output=True,
        )

    def pull_if_needed(self, target: str) -> None:
        if not target.startswith("origin/"):
            return
        typer.secho("📥 Pulling latest changes...", fg="cyan")
        try:
            subprocess.run(  # noqa: S603
                [self.git_path, "pull"],
                cwd=self.install_dir,
                check=True,
                capture_output=True,
            )
        except subprocess.CalledProcessError as e:
            err_msg = e.stderr.strip() if e.stderr else str(e)
            typer.secho(f"⚠️ Warning: git pull failed: {err_msg}", fg="yellow")

    def install_dependencies(self) -> None:
        typer.secho("📦 Installing updated dependencies...", fg="cyan")
        subprocess.run(  # noqa: S603
            [self.poetry_path, "install", "--only", "main", "--no-interaction"],
            cwd=self.install_dir,
            check=True,
        )

    def run_migrations(self, python_exe: str) -> None:
        typer.secho("⚙️ Running configuration updates/migrations...", fg="cyan")
        subprocess.run(  # noqa: S603
            [python_exe, "-m", "commit_builder", "update"],
            cwd=self.install_dir,
            check=True,
        )

    def verify_version(self, python_exe: str) -> None:
        typer.secho("🔍 Verifying installation version...", fg="cyan")
        subprocess.run(  # noqa: S603
            [python_exe, "-m", "commit_builder", "version"],
            cwd=self.install_dir,
            check=True,
        )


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


def _run_schema_migration() -> None:
    try:
        factory = AdapterFactory()
        config_port: ConfigPort = factory.create_config_port()
        config_port.load()
        typer.secho("✅ Configuration validated and updated to the latest schema version.", fg="green", bold=True)
    except Exception as e:
        print_error(f"Failed to update configuration: {e}")
        raise typer.Exit(code=1) from e


def _run_full_update(version: str) -> None:
    install_dir = _get_install_dir()
    updater = AppUpdater(install_dir, CONFIG_FILE)
    try:
        updater.backup_config()
        updater.check_git_repository()
        updater.fetch_tags()
        target = version
        if version == "--latest":
            target = updater.resolve_latest_tag()
        updater.checkout_target(target)
        updater.pull_if_needed(target)
        updater.install_dependencies()
        python_exe = str(install_dir / ".venv" / "bin" / "python")
        updater.run_migrations(python_exe)
        updater.verify_version(python_exe)
        typer.secho(f"🎉 CommitBuilder successfully updated to {target}.", fg="green", bold=True)
    except Exception as e:
        print_error(f"Update failed: {e}")
        raise typer.Exit(code=1) from e


def update_command(
    version: str | None = typer.Argument(
        None,
        help=(
            "Version tag (e.g. v0.2.0) to update the application code. "
            "If not provided, only updates configuration schema."
        ),
    ),
    latest: bool = typer.Option(
        False,
        "--latest",
        help="Update the application code to the latest tagged release.",
    ),
) -> None:
    if latest:
        _run_full_update("--latest")
        return
    if version is not None:
        _run_full_update(version)
        return
    _run_schema_migration()
