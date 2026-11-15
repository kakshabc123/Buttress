"""Machine-readable dependency map CLI command (`buttress map`).

Adheres strictly to CLI.md Section 11 and FEATURES.md Section 25.2 (TACH-25).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.application.report_service import ReportService
from buttress.configuration.precedence import resolve_project_configuration

console = Console()


@click.command(name="map")
@click.option(
    "--direction",
    type=click.Choice(["dependencies", "dependents", "both"], case_sensitive=False),
    default="both",
    help="Relationship direction to map (dependencies, dependents, both).",
)
@click.option(
    "-o",
    "--output",
    "output_file",
    type=click.Path(file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help="Write dependency map JSON to file.",
)
@click.pass_obj
def map_cmd(
    ctx: ApplicationContext,
    direction: str,
    output_file: Optional[Path],
) -> None:
    """Generate structured JSON dependency map for the project repository."""
    config, _ = resolve_project_configuration(ctx)
    analysis_service = AnalysisService()
    report_service = ReportService(console=console)

    scan_result = analysis_service.scan_project(ctx, config)
    dep_map = report_service.generate_dependency_map(scan_result.graph)

    # Filter direction if specified
    if direction == "dependencies":
        for mod_data in dep_map.get("modules", {}).values():
            mod_data.pop("dependents", None)
            mod_data.pop("dependents_count", None)
    elif direction == "dependents":
        for mod_data in dep_map.get("modules", {}).values():
            mod_data.pop("dependencies", None)
            mod_data.pop("dependencies_count", None)

    json_output = json.dumps(dep_map, indent=2)

    if output_file:
        output_file.write_text(json_output, encoding="utf-8")
        console.print(f"Dependency map written to [green]{output_file}[/green]")
    else:
        click.echo(json_output)

