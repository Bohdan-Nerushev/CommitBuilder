from rich.console import Console
from rich.table import Table

from commit_builder.domain.entities.prompt import Prompt
from commit_builder.domain.entities.provider import Provider

console = Console()


def print_provider_table(providers: list[Provider], default_name: str) -> None:
    table = Table(title="AI Providers")
    table.add_column("Default", justify="center")
    table.add_column("Name", style="cyan")
    table.add_column("Model", style="green")
    table.add_column("Key Ref", style="magenta")

    for p in providers:
        is_default = "*" if p.name == default_name or p.is_default else ""
        table.add_row(is_default, p.name, p.model, p.key_ref)

    console.print(table)


def print_prompt_table(prompts: list[Prompt]) -> None:
    table = Table(title="Prompts")
    table.add_column("System", justify="center")
    table.add_column("Name", style="cyan")
    table.add_column("Type", style="green")
    table.add_column("Active", justify="center")

    for p in prompts:
        system = "Y" if p.is_system else "N"
        active = "Y" if p.is_active else "N"
        table.add_row(system, p.name, p.prompt_type.value, active)

    console.print(table)
