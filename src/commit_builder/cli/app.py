import uuid

import structlog.contextvars
import typer

from commit_builder.cli.commands.create import app as create_app
from commit_builder.cli.commands.prompt import app as prompt_app
from commit_builder.cli.commands.provider import app as provider_app
from commit_builder.cli.commands.review import review_command
from commit_builder.cli.commands.uninstall import uninstall_command
from commit_builder.cli.commands.update import update_command
from commit_builder.cli.commands.version_cmd import version_command
from commit_builder.infrastructure.logging import configure_logging

app = typer.Typer(name="commit-builder", help="AI-powered git commit assistant")

app.add_typer(create_app, name="create")
app.add_typer(provider_app, name="provider")
app.add_typer(prompt_app, name="prompt")
app.command(name="review")(review_command)
app.command(name="version")(version_command)
app.command(name="update")(update_command)
app.command(name="uninstall")(uninstall_command)


@app.callback()
def main(
    debug: bool = typer.Option(False, "--debug", help="Enable debug logging")
) -> None:
    configure_logging(debug=debug)
    correlation_id = str(uuid.uuid4())
    structlog.contextvars.bind_contextvars(correlation_id=correlation_id)

