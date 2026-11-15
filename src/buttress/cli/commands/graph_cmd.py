"""Graph export CLI command (`buttress graph`).

Adheres strictly to CLI.md Section 12 and FEATURES.md Section 14 (DOT, Mermaid, JSON).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.application.report_service import ReportService
from buttress.configuration.precedence import resolve_project_configuration
from buttress.infrastructure.exporters.json_export import export_graph_json

console = Console()


@click.command(name="graph")
@click.option(
    "-f",
    "--format",
    "export_format",
    type=click.Choice(["dot", "mermaid", "json"], case_sensitive=False),
    default="dot",
    help="Export format for dependency graph (dot, mermaid, json).",
)
@click.option(
    "-o",
    "--output",
    "output_file",
    type=click.Path(file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help="Output file path (prints to standard output if not provided).",
)
@click.pass_obj
def graph_cmd(
    ctx: ApplicationContext,
    export_format: str,
    output_file: Optional[Path],
) -> None:
    """Generate textual Graphviz DOT, Mermaid, or JSON dependency graph representations."""
    config, _ = resolve_project_configuration(ctx)
    analysis_service = AnalysisService()
    report_service = ReportService(console=console)

    scan_result = analysis_service.scan_project(ctx, config)
    graph = scan_result.graph

    if export_format == "dot":
        content = report_service.format_dot(graph)
    elif export_format == "mermaid":
        content = report_service.format_mermaid(graph)
    else:
        content = export_graph_json(graph)

    if output_file:
        output_file.write_text(content, encoding="utf-8")
        console.print(f"Graph exported to [green]{output_file}[/green]")
    else:
        click.echo(content)

