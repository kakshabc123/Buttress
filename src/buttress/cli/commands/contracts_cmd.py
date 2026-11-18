"""Contract discovery and plugin inspection CLI command suite (`buttress contracts`).

Adheres strictly to CLI.md and ARCHITECTURE.md Layer 1.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from buttress.application.context import ApplicationContext
from buttress.configuration.discovery import find_config_file
from buttress.configuration.loader import load_config
from buttress.contracts.registry import ContractRegistry
from buttress.plugins.loader import PluginLoader

console = Console()
err_console = Console(stderr=True)


@click.group(name="contracts", invoke_without_command=True)
@click.pass_context
def contracts_group(ctx: click.Context) -> None:
    """Inspect registered architectural contract types and custom plugins."""
    if ctx.invoked_subcommand is None:
        ctx.invoke(contracts_list)


@contracts_group.command(name="list")
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output contract type metadata as structured JSON.",
)
@click.option(
    "--builtin-only",
    is_flag=True,
    help="Only list standard built-in contracts.",
)
@click.option(
    "--plugins-only",
    is_flag=True,
    help="Only list custom plugin contracts.",
)
@click.pass_obj
def contracts_list(
    app_ctx: Optional[ApplicationContext],
    as_json: bool,
    builtin_only: bool,
    plugins_only: bool,
) -> None:
    """List all available built-in and plugin-provided architectural contract evaluators."""
    registry = ContractRegistry(discover_entrypoints=True)

    # Discover plugins defined in project configuration if available
    project_root = app_ctx.project_root if app_ctx else Path.cwd()
    config_path = app_ctx.config_path if app_ctx else None

    found_cfg = find_config_file(project_root, config_path)
    if found_cfg:
        try:
            cfg = load_config(found_cfg)
            if cfg.plugins:
                loader = PluginLoader(registry=registry, project_root=found_cfg.parent)
                loader.load_all(cfg.plugins)
        except Exception as exc:
            if not as_json:
                err_console.print(f"[yellow]Warning: Could not load project plugins from {found_cfg.name}: {exc}[/yellow]")

    metadata_list = registry.list_metadata()

    if builtin_only:
        metadata_list = [m for m in metadata_list if m.is_builtin]
    elif plugins_only:
        metadata_list = [m for m in metadata_list if not m.is_builtin]

    if as_json:
        data = [m.to_dict() for m in metadata_list]
        click.echo(json.dumps(data, indent=2))
        return

    table = Table(
        title=f"Buttress Contract Evaluators ({len(metadata_list)} available)",
        header_style="bold magenta",
        show_lines=True,
    )
    table.add_column("Type", style="bold cyan", no_wrap=True)
    table.add_column("Class", style="white")
    table.add_column("Origin", style="green", no_wrap=True)
    table.add_column("Required Fields", style="yellow")
    table.add_column("Description", style="dim")

    for meta in metadata_list:
        if getattr(meta, "source", "") == "custom_builder":
            origin_label = "[bold purple]Custom Builder[/bold purple]"
        elif meta.is_builtin:
            origin_label = "[green]Built-in[/green]"
        else:
            origin_label = "[magenta]Custom Plugin[/magenta]"
        req_str = ", ".join(meta.required_fields) if meta.required_fields else "(none)"
        table.add_row(
            meta.contract_type,
            meta.class_name,
            origin_label,
            req_str,
            meta.description,
        )

    console.print()
    console.print(table)
    console.print()
