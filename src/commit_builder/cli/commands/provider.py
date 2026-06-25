from typing import cast

import typer

from commit_builder.application import ManageProviderRequest, ManageProviderUseCase
from commit_builder.cli.formatters import print_error, print_provider_table
from commit_builder.domain.entities.provider import Provider
from commit_builder.infrastructure.factories import AdapterFactory

app = typer.Typer(help="Manage AI providers configuration")


@app.command(name="add")
def add_provider(
    name: str = typer.Option(..., help="Provider name"),
    model: str = typer.Option(..., help="LLM model name"),
    key: str = typer.Option(..., help="API key for the provider"),
    is_default: bool = typer.Option(
        False, "--default", help="Set as default provider"
    ),
) -> None:
    factory = AdapterFactory()
    use_case = ManageProviderUseCase(
        config_port=factory.create_config_port(),
        secret_port=factory.create_secret_port(),
    )
    req = ManageProviderRequest(
        action="add",
        name=name,
        model=model,
        api_key=key,
        is_default=is_default,
    )
    try:
        use_case.execute(req)
        typer.secho(f"✅ Provider '{name}' added successfully.", fg="green", bold=True)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="list")
def list_providers() -> None:
    factory = AdapterFactory()
    config_port = factory.create_config_port()
    use_case = ManageProviderUseCase(
        config_port=config_port,
        secret_port=factory.create_secret_port(),
    )
    req = ManageProviderRequest(action="list")
    try:
        providers = use_case.execute(req)
        config = config_port.load()
        default_name = config.get("general", {}).get("default_provider", "")
        print_provider_table(cast(list[Provider], providers), default_name)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="remove")
def remove_provider(
    name: str = typer.Option(..., help="Provider name to remove")
) -> None:
    factory = AdapterFactory()
    delete_key = typer.confirm("Do you want to delete the API key?")
    use_case = ManageProviderUseCase(
        config_port=factory.create_config_port(),
        secret_port=factory.create_secret_port(),
    )
    req = ManageProviderRequest(action="remove", name=name, delete_key=delete_key)
    try:
        use_case.execute(req)
        typer.secho(f"✅ Provider '{name}' removed successfully.", fg="green", bold=True)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="update")
def update_provider(
    name: str = typer.Option(..., help="Provider name to update"),
    model: str | None = typer.Option(None, help="New LLM model name"),
    key: str | None = typer.Option(None, help="New API key for the provider"),
) -> None:
    factory = AdapterFactory()
    use_case = ManageProviderUseCase(
        config_port=factory.create_config_port(),
        secret_port=factory.create_secret_port(),
    )
    req = ManageProviderRequest(
        action="update", name=name, model=model, api_key=key
    )
    try:
        use_case.execute(req)
        typer.secho(f"✅ Provider '{name}' updated successfully.", fg="green", bold=True)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="select")
def select_provider(
    name: str = typer.Option(..., help="Set provider name as default")
) -> None:
    factory = AdapterFactory()
    use_case = ManageProviderUseCase(
        config_port=factory.create_config_port(),
        secret_port=factory.create_secret_port(),
    )
    req = ManageProviderRequest(action="select", name=name)
    try:
        use_case.execute(req)
        typer.secho(f"⭐ Provider '{name}' set as default successfully.", fg="green", bold=True)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e
