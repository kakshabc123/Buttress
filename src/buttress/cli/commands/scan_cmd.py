"""Source and dependency scan CLI command (`buttress scan`)."""

from __future__ import annotations

import io
import json
import time
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.cli.errors import get_output_console
from buttress.configuration.precedence import resolve_project_configuration

console = Console()
err_console = Console(stderr=True)


@click.command(name="scan")
@click.option(
    "--scope",
    type=click.Path(exists=True, path_type=Path),
    default=None,
    help="Restrict analysis scope to a specific directory or file.",
)
@click.option(
    "--module",
    "target_module",
    type=str,
    default=None,
    help="Restrict analysis to a specific Python module name.",
)
@click.option(
    "--full",
    is_flag=True,
    help="Force a full repository scan bypassing incremental caches.",
)
@click.option(
    "--include-external",
    is_flag=True,
    help="Include external third-party dependencies in graph output.",
)
@click.option(
    "--include-tests",
    is_flag=True,
    help="Include test directories in analysis scan.",
)
@click.option(
    "--include-type-checking",
    is_flag=True,
    help="Include type-checking imports (if TYPE_CHECKING:).",
)
@click.option(
    "--workspace",
    type=str,
    default=None,
    help="Restrict analysis to a specific named workspace.",
)
@click.option(
    "-o",
    "--output",
    "output_file",
    type=click.Path(file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help="Write scan report to file.",
)
@click.option(
    "-f",
    "--format",
    "output_format",
    type=click.Choice(["terminal", "json"], case_sensitive=False),
    default="terminal",
    help="Scan output format.",
)
@click.pass_obj
def scan_cmd(
    ctx: ApplicationContext,
    scope: Optional[Path],
    target_module: Optional[str],
    workspace: Optional[str],
    full: bool,
    include_external: bool,
    include_tests: bool,
    include_type_checking: bool,
    output_file: Optional[Path],
    output_format: str,
) -> None:
    """Scan Python source files, extract imports, and report dependency graph metrics."""
    config, _ = resolve_project_configuration(ctx)

    if full:
        ctx.cache_enabled = False

    if include_external:
        config.include_external = True

    if include_type_checking:
        config.include_type_checking = True

    if include_tests:
        config.exclude_patterns = [p for p in config.exclude_patterns if "test" not in p]

    start_time = time.time()
    service = AnalysisService()
    try:
        scan_result = service.scan_project(ctx, config, workspace=workspace)
    except ValueError as exc:
        err_console.print(f"[bold red]Workspace Error:[/bold red] {exc}")
        raise click.exceptions.Exit(2) from exc
    duration = time.time() - start_time

    selected_modules = set(scan_result.graph.nodes)
    if scope is not None:
        scope_resolved = scope.resolve()
        scoped_mods: set[str] = set()
        for mod_name, mod_obj in scan_result.project.modules.items():
            for sf in mod_obj.source_files:
                sf_resolved = sf.path.resolve()
                if sf_resolved == scope_resolved or scope_resolved in sf_resolved.parents:
                    scoped_mods.add(mod_name)
                    break
        selected_modules &= scoped_mods

    if target_module:
        clean_mod = target_module.strip().strip(".")
        selected_modules = {
            m for m in selected_modules
            if m == clean_mod or m.startswith(f"{clean_mod}.")
        }

    filtered = scope is not None or bool(target_module)
    active_graph = scan_result.graph.subgraph(selected_modules) if filtered else scan_result.graph

    if filtered:
        total_files = sum(
            len(scan_result.project.modules[m].source_files)
            for m in selected_modules
            if m in scan_result.project.modules
        )
        total_imports = sum(1 for imp in scan_result.imports if imp.source_module in selected_modules)
        unresolved_count = sum(1 for imp in scan_result.unresolved_imports if imp.source_module in selected_modules)
    else:
        total_files = scan_result.scanned_files_count or len(scan_result.project.modules)
        total_imports = len(scan_result.imports)
        unresolved_count = len(scan_result.unresolved_imports)

    nodes_count = active_graph.node_count
    edges_count = active_graph.edge_count

    summary_data = {
        "project": ctx.project_root.name,
        "files_scanned": total_files,
        "import_statements": total_imports,
        "graph_nodes": nodes_count,
        "graph_edges": edges_count,
        "unresolved_imports": unresolved_count,
        "execution_time_seconds": round(duration, 3),
    }

    info_con = get_output_console(ctx, console)

    if output_format == "json":
        json_output = json.dumps(summary_data, indent=2)
        if output_file:
            output_file.parent.mkdir(parents=True, exist_ok=True)
            output_file.write_text(json_output, encoding="utf-8")
            info_con.print(f"Scan metrics written to [green]{output_file}[/green]")
        else:
            click.echo(json_output)
        return

    # Terminal format (record into off-screen StringIO if writing -o/--output, print to terminal unless --quiet)
    record_console = Console(record=True, color_system=None, width=100, file=io.StringIO()) if output_file else None
    out_con = record_console or info_con

    out_con.print(f"\n[bold cyan]Buttress Source Scan: {ctx.project_root.name}[/bold cyan]\n")
    table = Table(show_header=False, box=None)
    table.add_row("Files scanned:", f"[green]{total_files}[/green]")
    table.add_row("Import statements found:", f"[green]{total_imports}[/green]")
    table.add_row("Dependency graph modules (nodes):", f"[yellow]{nodes_count}[/yellow]")
    table.add_row("Dependency graph edges:", f"[yellow]{edges_count}[/yellow]")
    table.add_row("Unresolved imports:", f"[red]{unresolved_count}[/red]" if unresolved_count else "[green]0[/green]")
    table.add_row("Execution time:", f"{duration:.2f}s")
    out_con.print(table)
    out_con.print("\n[bold green]✓ Scan completed successfully.[/bold green]\n")

    if output_file and record_console is not None:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        rendered_text = record_console.export_text()
        file_payload = (
            json.dumps(summary_data, indent=2)
            if output_file.suffix.lower() == ".json"
            else rendered_text
        )
        output_file.write_text(file_payload, encoding="utf-8")
        info_con.print(rendered_text)
        info_con.print(f"Scan metrics written to [green]{output_file}[/green]")
