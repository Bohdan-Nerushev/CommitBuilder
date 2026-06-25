
import typer

from commit_builder.application import ReviewCommitsRequest, ReviewCommitsUseCase
from commit_builder.cli.formatters import print_error, print_llm_response
from commit_builder.infrastructure.factories import AdapterFactory


def review_command(
    hash1: str = typer.Argument(..., help="First commit hash"),
    hash2: str = typer.Argument(..., help="Second commit hash"),
    ai: str | None = typer.Option(None, "--ai", help="Override AI provider"),
    prompt: str | None = typer.Option(
        None, "--prompt", help="Override prompt name"
    ),
) -> None:
    factory = AdapterFactory()
    git_port = factory.create_git_port()

    if not git_port.is_git_repository():
        print_error("Not a git repository")
        raise typer.Exit(code=1)

    llm_port = factory.create_llm_port()
    prompt_port = factory.create_prompt_port()
    config_port = factory.create_config_port()

    use_case = ReviewCommitsUseCase(
        git_port=git_port,
        llm_port=llm_port,
        prompt_port=prompt_port,
        config_port=config_port,
    )

    req = ReviewCommitsRequest(
        hash1=hash1,
        hash2=hash2,
        user_description=None,
        ai_override=ai,
        prompt_override=prompt,
    )

    try:
        res = use_case.execute(req)
        print_llm_response(res)
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e
