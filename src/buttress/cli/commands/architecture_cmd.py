"""Architecture drift and differential analysis CLI commands (`buttress architecture diff` / `buttress diff`)."""

from __future__ import annotations

import io
import json
import subprocess
import tarfile
import tempfile
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from buttress.analysis.scanner import ProjectScanner
from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.cli.formatters.console import print_layer_tree
from buttress.configuration.models import ButtressConfig
from buttress.configuration.precedence import resolve_project_configuration
from buttress.domain.graph import DependencyGraph
from buttress.infrastructure.vcs.git_adapter import GitAdapter

console = Console()


def _scan_git_revision(repo_dir: Path, rev: str, config: ButtressConfig, git: GitAdapter) -> Optional[DependencyGraph]:
    """Scan Python modules at a Git revision without modifying the working tree."""
    clean_rev = rev.strip()
    if not clean_rev or clean_rev.startswith("-") or "\x00" in clean_rev:
        return None
    try:
        git._run_git(repo_dir, ["rev-parse", "--verify", f"{clean_rev}^{{commit}}"])
    except Exception:
        return None

    try:
        proc = subprocess.run(
            [git.git_binary, "archive", "--format=tar", clean_rev],
            cwd=repo_dir,
            capture_output=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError, OSError):
        return None

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_root = Path(tmpdir)
        with tarfile.open(fileobj=io.BytesIO(proc.stdout), mode="r:*") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                if not (member.name.endswith(".py") or member.name.endswith(".pyi")):
                    continue
                if ".." in Path(member.name).parts:
                    continue
                dest = (tmp_root / member.name).resolve()
                try:
                    dest.relative_to(tmp_root.resolve())
                except ValueError:
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                extracted = tf.extractfile(member)
                if extracted is not None:
                    dest.write_bytes(extracted.read())

        scanner = ProjectScanner()
        return scanner.scan(tmp_root, config).graph


@click.group(name="architecture")
def architecture_group() -> None:
    """Analyze architectural drift and structural differences between revisions."""
    pass


@click.command(name="diff")
@click.option(
    "--base",
    "base_ref",
    type=str,
    default="HEAD~1",
    help="Base Git revision to compare against (defaults to HEAD~1).",
)
@click.option(
    "--head",
    "head_ref",
    type=str,
    default="HEAD",
    help="Target Git revision (defaults to HEAD).",
)
@click.option(
    "-f",
    "--format",
    "output_format",
    type=click.Choice(["terminal", "json"], case_sensitive=False),
    default="terminal",
    help="Output format (terminal, json).",
)
@click.pass_obj
def diff_cmd(
    ctx: ApplicationContext,
    base_ref: str,
    head_ref: str,
    output_format: str,
) -> None:
    """Compare architecture and dependency relationships across revisions."""
    config, _ = resolve_project_configuration(ctx)
    analysis_service = AnalysisService()
    git = GitAdapter()

    scan_result = analysis_service.scan_project(ctx, config)
    is_git = git.is_git_repository(ctx.project_root)
    changed_files = git.get_changed_files(ctx.project_root, base_ref, head_ref) if is_git else []
    changed_modules = sorted(git.map_files_to_modules(changed_files, scan_result.project))

    # When comparing against an explicit non-HEAD revision, scan that revision snapshot instead of the dirty working tree
    head_graph = (
        _scan_git_revision(ctx.project_root, head_ref, config, git)
        if is_git and head_ref != "HEAD"
        else None
    )
    graph = head_graph if head_graph is not None else scan_result.graph
    base_graph = _scan_git_revision(ctx.project_root, base_ref, config, git) if is_git else None
    current_edges = {
        (src, tgt) for src in graph.nodes for tgt in graph.direct_dependencies(src)
    }

    added_modules: list[str] = []
    removed_modules: list[str] = []
    added_edges: list[str] = []
    removed_edges: list[str] = []

    if base_graph is not None:
        base_nodes = set(base_graph.nodes)
        curr_nodes = set(graph.nodes)
        added_modules = sorted(curr_nodes - base_nodes)
        removed_modules = sorted(base_nodes - curr_nodes)

        base_edges = {
            (src, tgt) for src in base_graph.nodes for tgt in base_graph.direct_dependencies(src)
        }
        added_edges = [f"{s} -> {t}" for s, t in sorted(current_edges - base_edges)]
        removed_edges = [f"{s} -> {t}" for s, t in sorted(base_edges - current_edges)]

    drift_detected = bool(
        changed_modules or added_modules or removed_modules or added_edges or removed_edges
    )

    diff_summary = {
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_graph_available": base_graph is not None,
        "current_modules": graph.node_count,
        "current_edges": graph.edge_count,
        "changed_files_count": len(changed_files),
        "changed_modules": changed_modules,
        "added_modules": added_modules,
        "removed_modules": removed_modules,
        "added_edges": added_edges,
        "removed_edges": removed_edges,
        "drift_detected": drift_detected,
    }

    if output_format == "json":
        click.echo(json.dumps(diff_summary, indent=2))
        return

    console.print(f"\n[bold cyan]Architecture Differential Analysis ({base_ref} → {head_ref})[/bold cyan]\n")
    table = Table(header_style="bold cyan")
    table.add_column("Metric", style="yellow")
    table.add_column("Value")

    table.add_row("Base Revision", base_ref)
    table.add_row("Head Revision", head_ref)
    table.add_row("Modules in Active Graph", str(graph.node_count))
    table.add_row("Edges in Active Graph", str(graph.edge_count))
    table.add_row("Modified Source Files", str(len(changed_files)))
    table.add_row("Affected Modules", ", ".join(changed_modules) if changed_modules else "[green]None[/green]")
    if base_graph is not None:
        table.add_row("Added / Removed Modules", f"+{len(added_modules)} / -{len(removed_modules)}")
        table.add_row("Added / Removed Edges", f"+{len(added_edges)} / -{len(removed_edges)}")
    table.add_row("Architectural Drift", "[yellow]Drift detected[/yellow]" if drift_detected else "[green]None detected[/green]")

    console.print(table)
    if drift_detected:
        console.print(f"\n[yellow]Architectural changes detected ({len(added_edges)} edge(s) added, {len(removed_edges)} removed).[/yellow]\n")
    else:
        console.print("\n[bold green]✓ Architectural structure matches expected baseline state.[/bold green]\n")


@architecture_group.command(name="layers")
@click.pass_obj
def architecture_layers_cmd(ctx: ApplicationContext) -> None:
    """Visualize configured architectural layer hierarchies in the terminal."""
    config, _ = resolve_project_configuration(ctx)
    layer_contracts = [
        c for c in config.contracts
        if c.get("type", "").lower() == "layers"
    ]

    if not layer_contracts:
        console.print("[yellow]No Layers contracts configured in active configuration.[/yellow]")
        return

    for c in layer_contracts:
        layers = c.get("layers") or []
        containers = c.get("containers")
        rule_name = c.get("name", "Layers")
        if layers:
            print_layer_tree(console, layers=layers, containers=containers, rule_name=rule_name)
        dimensions = c.get("dimensions") or []
        if isinstance(dimensions, dict):
            for dim_name, dim_val in dimensions.items():
                d_layers = dim_val.get("layers", []) if isinstance(dim_val, dict) else dim_val
                d_containers = dim_val.get("containers", containers) if isinstance(dim_val, dict) else containers
                if d_layers:
                    print_layer_tree(console, layers=d_layers, containers=d_containers, rule_name=f"{rule_name} ({dim_name})")
        elif isinstance(dimensions, list):
            for idx, dim_val in enumerate(dimensions, start=1):
                d_name = dim_val.get("name", f"Dimension {idx}") if isinstance(dim_val, dict) else f"Dimension {idx}"
                d_layers = dim_val.get("layers", []) if isinstance(dim_val, dict) else dim_val
                d_containers = dim_val.get("containers", containers) if isinstance(dim_val, dict) else containers
                if d_layers:
                    print_layer_tree(console, layers=d_layers, containers=d_containers, rule_name=f"{rule_name} ({d_name})")


# Register diff under architecture group as well
architecture_group.add_command(diff_cmd, name="diff")
