"""Unused and dead-code candidate discovery CLI command suite (`buttress deadcode`).

Adheres strictly to CLI.md Section 17 and FEATURES.md Section 25.3 (CR-25).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.configuration.precedence import resolve_project_configuration

console = Console()


@click.group(name="deadcode")
def deadcode_group() -> None:
    """Identify potentially dead or unreferenced modules and symbols."""
    pass


@deadcode_group.command(name="scan")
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
    help="Write deadcode analysis report to file.",
)
@click.pass_obj
def deadcode_scan(ctx: ApplicationContext, output_format: str, output_file: Optional[Path]) -> None:
    """Scan dependency graph for modules with zero incoming dependent imports."""
    config, _ = resolve_project_configuration(ctx)
    analysis_service = AnalysisService()

    scan_result = analysis_service.scan_project(ctx, config)
    graph = scan_result.graph

    # Find modules with in-degree 0 (no incoming imports)
    deadcode_candidates = []
    for mod in sorted(graph.nodes):
        # Exclude entrypoints and root modules like __main__, __init__, cli
        if mod.endswith(".__main__") or mod.endswith(".cli") or "." not in mod:
            continue
        dependents = graph.direct_dependents(mod)
        if not dependents:
            deadcode_candidates.append(mod)

    report_data = {
        "project": ctx.project_root.name,
        "total_modules": graph.node_count,
        "deadcode_candidates_count": len(deadcode_candidates),
        "unreferenced_modules": deadcode_candidates,
    }

    if output_format == "json":
        json_str = json.dumps(report_data, indent=2)
        if output_file:
            output_file.write_text(json_str, encoding="utf-8")
            console.print(f"Report saved to [green]{output_file}[/green]")
        else:
            click.echo(json_str)
        return

    console.print(f"\n[bold cyan]Buttress Dead-Code Candidate Scan: {ctx.project_root.name}[/bold cyan]\n")
    if not deadcode_candidates:
        console.print("[bold green]✓ Zero unreferenced candidate modules discovered.[/bold green]\n")
        return

    table = Table(title=f"Potentially Unreferenced Modules ({len(deadcode_candidates)})", header_style="bold yellow")
    table.add_column("Module Path", style="cyan")
    table.add_column("Reason", style="dim")

    for candidate in deadcode_candidates:
        table.add_row(candidate, "Zero internal incoming imports")

    console.print(table)
    console.print(
        "\n[dim]Note: Verify if these modules are external entrypoints or dynamic imports before deleting.[/dim]\n"
    )
