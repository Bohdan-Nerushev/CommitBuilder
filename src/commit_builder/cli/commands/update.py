import typer

from commit_builder.cli.formatters import print_error
from commit_builder.infrastructure.factories import AdapterFactory


def update_command() -> None:
    try:
        factory = AdapterFactory()
        config_port = factory.create_config_port()
        config_port.load()
        typer.echo("Configuration validated and updated to the latest schema version.")
    except Exception as e:
        print_error(f"Failed to update configuration: {e}")
        raise typer.Exit(code=1) from e
