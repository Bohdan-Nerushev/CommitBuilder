from rich.console import Console
from rich.table import Table

from commit_builder.domain.entities.prompt import Prompt
from commit_builder.domain.entities.provider import Provider

console = Console()


def print_provider_table(providers: list[Provider], default_name: str) -> None:
    table = Table(
        title="🤖 AI Providers Registered in CommitBuilder",
        header_style="bold magenta",
        border_style="cyan",
    )
    table.add_column("Default", justify="center")
    table.add_column("Name", style="bold cyan")
    table.add_column("Model", style="bold green")
    table.add_column("Key Reference", style="bold bright_black")

    for p in providers:
        is_default = "⭐ [bold yellow]default[/bold yellow]" if p.name == default_name or p.is_default else ""
        table.add_row(is_default, p.name, p.model, p.key_ref)

    console.print(table)


def print_prompt_table(prompts: list[Prompt]) -> None:
    table = Table(
        title="📝 LLM Prompt Templates",
        header_style="bold magenta",
        border_style="cyan",
    )
    table.add_column("System", justify="center")
    table.add_column("Name", style="bold cyan")
    table.add_column("Type", style="bold green")
    table.add_column("Active", justify="center")

    for p in prompts:
        system = "⚙️ [bold blue]System[/bold blue]" if p.is_system else "👤 [bold yellow]User[/bold yellow]"
        active = "✅" if p.is_active else "❌"
        table.add_row(system, p.name, p.prompt_type.value, active)

    console.print(table)
