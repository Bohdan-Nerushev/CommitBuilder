from rich.console import Console

from commit_builder.application.dto.llm_response_dto import LLMResponseDTO

console = Console()


def print_llm_response(response: LLMResponseDTO) -> None:
    console.print("\n[bold green]=== Generated Content ===[/bold green]")
    console.print(response.content)
    console.print()
    console.print(f"[dim]Model Used: {response.model_used}[/dim]")
    console.print(f"[dim]Prompt Used: {response.prompt_used}[/dim]")
    if response.tokens_used is not None:
        console.print(f"[dim]Tokens Used: {response.tokens_used}[/dim]")
    console.print(f"[dim]Duration: {response.duration_ms} ms[/dim]\n")


error_console = Console(stderr=True)


def print_error(message: str) -> None:
    error_console.print(f"[bold red]Error: {message}[/bold red]")
