import select
import sys

import typer

from commit_builder.application import (
    CreateCommitNameRequest,
    CreateCommitNameUseCase,
)
from commit_builder.cli.formatters import print_error, print_llm_response
from commit_builder.infrastructure.factories import AdapterFactory

app = typer.Typer(help="Generate commit naming and options")


def input_with_timeout(prompt: str, timeout: float = 7.0) -> str | None:
    print(prompt, end="", flush=True)
    try:
        rlist, _, _ = select.select([sys.stdin], [], [], timeout)
        if rlist:
            return sys.stdin.readline().strip()
    except (OSError, ValueError, AttributeError):
        return sys.stdin.readline().strip()
    print("\nTimeout reached. Proceeding...")
    return None


@app.command(name="name")
def create_name(
    review: bool = typer.Option(
        False, "--review", "-rev", help="Run code review too"
    ),
    ai: str | None = typer.Option(None, "--ai", help="Override AI provider"),
    prompt: str | None = typer.Option(
        None, "--prompt", help="Override prompt name"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Verbose output"
    ),
) -> None:
    factory = AdapterFactory()
    git_port = factory.create_git_port()
    config_port = factory.create_config_port()

    if not git_port.is_git_repository():
        print_error("Not a git repository")
        raise typer.Exit(code=1)

    user_desc = input_with_timeout("Describe the purpose of the changes (optional): ", 7.0)

    llm_port = factory.create_llm_port()
    prompt_port = factory.create_prompt_port()

    use_case = CreateCommitNameUseCase(
        git_port=git_port,
        llm_port=llm_port,
        prompt_port=prompt_port,
        config_port=config_port,
    )

    req = CreateCommitNameRequest(
        user_description=user_desc,
        ai_override=ai,
        prompt_override=prompt,
        with_review=review,
    )

    try:
        res = use_case.execute(req)
        print_llm_response(res)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e
