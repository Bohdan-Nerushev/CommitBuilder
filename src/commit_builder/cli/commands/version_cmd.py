import typer

from commit_builder.version import __version__


def version_command() -> None:
    typer.secho(f"🚀 CommitBuilder version {__version__}", fg="cyan", bold=True)
