"""Dependency explanation CLI command (`buttress explain`)."""

from __future__ import annotations

import json
from typing import Optional

import click
from rich.console import Console

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.application.report_service import ReportService
from buttress.configuration.precedence import resolve_project_configuration

console = Console()
err_console = Console(stderr=True)


@click.command(name="explain")
@click.argument("source_module", required=True)
@click.argument("target_module", required=False)
@click.option(
    "--dependencies",
    is_flag=True,
    help="Display all direct dependencies of source_module.",
)
@click.option(
    "--dependents",
    is_flag=True,
    help="Display all direct dependents that import source_module.",
)
@click.option(
    "--direct-only",
    is_flag=True,
    help="Only display direct relationships without transitive chain expansion.",
)
@click.option(
    "-f",
    "--format",
    "output_format",
    type=click.Choice(["terminal", "json"], case_sensitive=False),
    default="terminal",
    help="Output format.",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output explanation as structured JSON.",
)
@click.pass_obj
def explain_cmd(
    ctx: ApplicationContext,
    source_module: str,
    target_module: Optional[str],
    dependencies: bool,
    dependents: bool,
    direct_only: bool,
    output_format: str,
    as_json: bool,
) -> None:
    """Explain import relationships and shortest dependency paths between modules."""
    use_json = as_json or output_format.lower() == "json"
    config, _ = resolve_project_configuration(ctx)
    analysis_service = AnalysisService()
    report_service = ReportService(console=console)

    scan_result = analysis_service.scan_project(ctx, config)
    graph = scan_result.graph

    if dependencies:
        deps = sorted(graph.direct_dependencies(source_module))
        if use_json:
            click.echo(json.dumps({"module": source_module, "dependencies": deps}, indent=2))
        else:
            console.print(f"\n[bold cyan]Direct dependencies of '{source_module}':[/bold cyan]")
            for dep in deps:
                console.print(f"  → [yellow]{dep}[/yellow]")
            console.print(f"[dim]Total: {len(deps)} module(s)[/dim]\n")
        return

    if dependents:
        deps = sorted(graph.direct_dependents(source_module))
        if use_json:
            click.echo(json.dumps({"module": source_module, "dependents": deps}, indent=2))
        else:
            console.print(f"\n[bold cyan]Modules depending on '{source_module}':[/bold cyan]")
            for dep in deps:
                console.print(f"  ← [yellow]{dep}[/yellow]")
            console.print(f"[dim]Total: {len(deps)} module(s)[/dim]\n")
        return

    if not target_module:
        err_console.print("[bold red]Error:[/bold red] Missing argument TARGET_MODULE. Specify target or use --dependencies / --dependents.")
        raise click.exceptions.Exit(2)

    if direct_only:
        edge = graph.get_edge(source_module, target_module)
        chain = [source_module, target_module] if edge else None
        if edge:
            loc_str = f" at {edge.sites[0].location.format_coordinates()}" if edge.sites else ""
            explanation = (
                f"Direct Dependency from '{source_module}' to '{target_module}':\n"
                f"  1. '{source_module}' imports '{target_module}' ({edge.count} import(s)){loc_str}"
            )
        else:
            explanation = f"No direct import from '{source_module}' to '{target_module}'."
    else:
        explanation = report_service.explain_relationship(graph, source_module, target_module)
        chain = graph.find_shortest_chain(source_module, target_module) if use_json else None

    if use_json:
        click.echo(json.dumps({
            "source": source_module,
            "target": target_module,
            "direct_only": direct_only,
            "connected": bool(chain),
            "chain": chain,
            "length": max(0, len(chain) - 1) if chain else 0,
        }, indent=2))
    else:
        console.print(f"\n[bold cyan]{explanation}[/bold cyan]\n")

