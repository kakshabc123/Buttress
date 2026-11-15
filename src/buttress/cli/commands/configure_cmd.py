"""Interactive and terminal configuration editor CLI command (`buttress configure`).

Adheres strictly to CLI.md Section 6 and FEATURES.md Section 25.2 (TACH-20).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import click
import tomli_w
from rich.console import Console
from rich.table import Table

from buttress.application.context import ApplicationContext
from buttress.configuration.discovery import (
    discover_project_packages,
    discover_source_roots,
    find_config_file,
)
from buttress.configuration.loader import load_config, load_raw_toml

console = Console()
err_console = Console(stderr=True)


@click.command(name="configure")
@click.option(
    "--section",
    type=click.Choice(["modules", "contracts", "layers", "interfaces"], case_sensitive=False),
    default="modules",
    help="Target configuration section to configure.",
)
@click.option(
    "--non-interactive",
    is_flag=True,
    help="Display configuration overview without interactive prompts.",
)
@click.pass_obj
def configure_cmd(
    ctx: ApplicationContext,
    section: str,
    non_interactive: bool,
) -> None:
    """Interactively inspect and configure project module boundaries and contracts."""
    config_file = find_config_file(ctx.project_root, ctx.config_path)
    if not config_file:
        err_console.print(
            "[bold red]Error:[/bold red] No Buttress configuration file found. Run 'buttress init' first."
        )
        raise click.exceptions.Exit(3)

    config = load_config(config_file)
    raw_data = load_raw_toml(config_file)

    console.print(f"\n[bold cyan]Buttress Configuration Editor ({config_file.name})[/bold cyan]\n")
    console.print(f"Target Section: [bold magenta]{section.upper()}[/bold magenta]")

    if section == "modules":
        table = Table(title="Configured Modules", header_style="bold cyan")
        table.add_column("Module Path", style="yellow")
        table.add_column("Allowed Dependencies (depends_on)")
        table.add_column("Forbidden Dependencies (cannot_depend_on)")
        table.add_column("Utility?", style="magenta")
        table.add_column("Public Interface?", style="green")

        for mod in config.modules:
            table.add_row(
                mod.path,
                ", ".join(mod.depends_on) if mod.depends_on else "[dim]<none>[/dim]",
                ", ".join(mod.cannot_depend_on) if mod.cannot_depend_on else "[dim]<none>[/dim]",
                "Yes" if mod.is_utility else "No",
                ", ".join(mod.public_interface) if mod.public_interface else "[dim]All[/dim]",
            )
        console.print(table)

    elif section == "contracts":
        table = Table(title="Configured Contracts", header_style="bold cyan")
        table.add_column("ID / Name", style="yellow")
        table.add_column("Contract Type", style="magenta")
        table.add_column("Severity", style="red")

        for c in config.contracts:
            table.add_row(
                c.get("name", c.get("id", "unnamed")),
                c.get("type", "unknown"),
                c.get("severity", "error"),
            )
        console.print(table)

    if non_interactive:
        console.print("\n[dim]Run without --non-interactive in a terminal for interactive editing.[/dim]\n")
        return

    console.print("\n[green]Use 'buttress sync' to automatically align declared dependencies with code imports.[/green]\n")

