"""Third-party external dependency check CLI command (`buttress check-external`).

Adheres strictly to CLI.md Section 14 and FEATURES.md Section 9/25.2 (TACH-21).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.configuration.precedence import resolve_project_configuration

console = Console()
err_console = Console(stderr=True)


@click.command(name="check-external")
@click.option(
    "--strict",
    is_flag=True,
    help="Fail on any uninstalled or undeclared third-party packages.",
)
@click.option(
    "-f",
    "--format",
    "output_format",
    type=click.Choice(["terminal", "json"], case_sensitive=False),
    default="terminal",
    help="Output format (terminal, json).",
)
@click.option(
    "-o",
    "--output",
    "output_file",
    type=click.Path(file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help="Save report to specified output path.",
)
@click.pass_obj
def check_external_cmd(
    ctx: ApplicationContext,
    strict: bool,
    output_format: str,
    output_file: Optional[Path],
) -> None:
    """Validate external third-party package imports against project dependencies."""
    config, _ = resolve_project_configuration(ctx)
    analysis_service = AnalysisService()

    scan_result = analysis_service.scan_project(ctx, config)
    check_result = analysis_service.check_external_dependencies(
        scan_result,
        declared_dependencies=[],
    )

    data = {
        "declared_dependencies": check_result.declared_dependencies,
        "used_external_modules": check_result.used_external_modules,
        "undeclared_modules": check_result.undeclared_modules,
        "uninstalled_modules": check_result.uninstalled_modules,
        "passed": not check_result.undeclared_modules and not check_result.uninstalled_modules,
    }

    if output_format == "json":
        json_str = json.dumps(data, indent=2)
        if output_file:
            output_file.write_text(json_str, encoding="utf-8")
            console.print(f"Report saved to [green]{output_file}[/green]")
        else:
            click.echo(json_str)
    else:
        console.print("\n[bold cyan]Third-Party External Dependency Check[/bold cyan]\n")
        table = Table(header_style="bold cyan")
        table.add_column("Category", style="yellow")
        table.add_column("Packages / Modules")

        table.add_row("Used External Modules", ", ".join(check_result.used_external_modules) or "[dim]<none>[/dim]")
        table.add_row("Undeclared Modules", f"[bold red]{', '.join(check_result.undeclared_modules)}[/bold red]" if check_result.undeclared_modules else "[green]None[/green]")
        table.add_row("Uninstalled Modules", f"[bold red]{', '.join(check_result.uninstalled_modules)}[/bold red]" if check_result.uninstalled_modules else "[green]None[/green]")

        console.print(table)

        if check_result.undeclared_modules or check_result.uninstalled_modules:
            console.print("\n[bold red]✗ External dependency check failed.[/bold red]\n")
        else:
            console.print("\n[bold green]✓ All external imports are installed and declared.[/bold green]\n")

    if check_result.undeclared_modules or (strict and check_result.uninstalled_modules):
        sys.exit(1)

    sys.exit(0)
