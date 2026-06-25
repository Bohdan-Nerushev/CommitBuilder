from rich.console import Console
from rich.panel import Panel

from commit_builder.application.dto.llm_response_dto import LLMResponseDTO

console = Console()


def print_llm_response(response: LLMResponseDTO) -> None:
    panel = Panel(
        response.content,
        title="✨ Generated Content ✨",
        border_style="bold green",
        expand=False
    )
    console.print()
    console.print(panel)
    console.print()
    console.print(f"[bold cyan]🤖 Model Used:[/bold cyan] {response.model_used}")
    console.print(f"[bold cyan]📝 Prompt Used:[/bold cyan] {response.prompt_used}")
    if response.tokens_used is not None:
        console.print(f"[bold cyan]🪙 Tokens Used:[/bold cyan] [bold yellow]{response.tokens_used}[/bold yellow]")
    console.print(f"[bold cyan]⏱️ Duration:[/bold cyan] [bold yellow]{response.duration_ms} ms[/bold yellow]\n")


error_console = Console(stderr=True)


def print_error(message: str) -> None:
    error_console.print(f"[bold red]❌ Error: {message}[/bold red]")

