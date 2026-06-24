import typer

from commit_builder.version import __version__


def version_command() -> None:
    typer.echo(f"CommitBuilder version {__version__}")
