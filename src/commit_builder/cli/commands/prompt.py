from typing import cast

import click
import typer

from commit_builder.application import (
    ManagePromptRequest,
    ManagePromptUseCase,
    RunCustomPromptRequest,
    RunCustomPromptUseCase,
)
from commit_builder.cli.formatters import (
    print_error,
    print_llm_response,
    print_prompt_table,
)
from commit_builder.domain.entities.prompt import Prompt
from commit_builder.infrastructure.factories import AdapterFactory

app = typer.Typer(help="Manage LLM prompts configuration")


@app.command(name="list")
def list_prompts() -> None:
    factory = AdapterFactory()
    use_case = ManagePromptUseCase(prompt_port=factory.create_prompt_port())
    req = ManagePromptRequest(action="list")
    try:
        prompts = use_case.execute(req)
        print_prompt_table(cast(list[Prompt], prompts))
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="show")
def show_prompt(
    name: str = typer.Argument(..., help="Prompt name to show")
) -> None:
    factory = AdapterFactory()
    use_case = ManagePromptUseCase(prompt_port=factory.create_prompt_port())
    req = ManagePromptRequest(action="show", name=name)
    try:
        prompt = cast(Prompt, use_case.execute(req))
        typer.echo(prompt.content)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="create")
def create_prompt(
    name: str = typer.Argument(..., help="Prompt name"),
    content: str = typer.Option(..., help="Prompt content"),
    prompt_type: str = typer.Option(
        "CUSTOM", help="Prompt type (COMMIT_NAME, CODE_REVIEW, CODE_DIFF, CUSTOM)"
    ),
) -> None:
    factory = AdapterFactory()
    use_case = ManagePromptUseCase(prompt_port=factory.create_prompt_port())
    req = ManagePromptRequest(
        action="create", name=name, content=content, prompt_type=prompt_type
    )
    try:
        use_case.execute(req)
        typer.secho(f"✅ Prompt '{name}' created successfully.", fg="green", bold=True)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="edit")
def edit_prompt(
    name: str = typer.Argument(..., help="Prompt name to edit")
) -> None:
    factory = AdapterFactory()
    prompt_port = factory.create_prompt_port()
    use_case = ManagePromptUseCase(prompt_port=prompt_port)

    # Fetch current content
    get_req = ManagePromptRequest(action="show", name=name)
    try:
        prompt = cast(Prompt, use_case.execute(get_req))
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e

    # Launch editor
    new_content = click.edit(text=prompt.content, extension=".txt")
    if new_content is None:
        typer.secho("ℹ️ No changes made.", fg="yellow")
        return

    new_content = new_content.strip()
    if new_content == prompt.content:
        typer.secho("ℹ️ No changes made.", fg="yellow")
        return

    # Update content
    edit_req = ManagePromptRequest(action="edit", name=name, content=new_content)
    try:
        use_case.execute(edit_req)
        typer.secho(f"✅ Prompt '{name}' updated successfully.", fg="green", bold=True)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="delete")
def delete_prompt(
    name: str = typer.Argument(..., help="Prompt name to delete")
) -> None:
    factory = AdapterFactory()
    use_case = ManagePromptUseCase(prompt_port=factory.create_prompt_port())
    req = ManagePromptRequest(action="delete", name=name)
    try:
        use_case.execute(req)
        typer.secho(f"✅ Prompt '{name}' deleted successfully.", fg="green", bold=True)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="copy")
def copy_prompt(
    source: str = typer.Argument(..., help="Source prompt name"),
    dest: str = typer.Argument(..., help="Destination prompt name"),
) -> None:
    factory = AdapterFactory()
    use_case = ManagePromptUseCase(prompt_port=factory.create_prompt_port())
    req = ManagePromptRequest(action="copy", name=source, dest_name=dest)
    try:
        use_case.execute(req)
        typer.secho(f"✅ Prompt '{source}' copied to '{dest}' successfully.", fg="green", bold=True)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e


@app.command(name="run")
def run_custom(
    user_message: str = typer.Argument(..., help="Message to send to LLM"),
    system_prompt: str = typer.Option(
        "You are a helpful assistant.", help="System prompt to use"
    ),
    ai: str | None = typer.Option(None, "--ai", help="Override AI provider"),
) -> None:
    factory = AdapterFactory()
    use_case = RunCustomPromptUseCase(
        llm_port=factory.create_llm_port(),
        config_port=factory.create_config_port(),
    )
    req = RunCustomPromptRequest(
        user_message=user_message,
        system_prompt=system_prompt,
        ai_override=ai,
    )
    try:
        res = use_case.execute(req)
        print_llm_response(res)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e
