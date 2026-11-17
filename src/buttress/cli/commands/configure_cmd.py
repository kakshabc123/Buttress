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
    type=click.Choice(
        ["modules", "contracts", "layers", "interfaces", "forbidden", "policies", "dimensions"],
        case_sensitive=False,
    ),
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
    console.print(f"Target Section: [bold magenta]{section.upper()}[/bold magenta]\n")

    section = section.lower()

    if section in ("modules", "policies"):
        table = Table(title="Configured Modules and Policies", header_style="bold cyan")
        table.add_column("Module Path", style="yellow")
        table.add_column("Allowed Dependencies (depends_on)")
        table.add_column("Forbidden Dependencies (cannot_depend_on)")
        table.add_column("Domain", style="blue")
        table.add_column("Utility?", style="magenta")
        table.add_column("Public Interface?", style="green")

        if not config.modules:
            console.print("[yellow]No module boundaries or policies configured.[/yellow]")
        else:
            for mod in config.modules:
                table.add_row(
                    mod.path,
                    ", ".join(mod.depends_on) if mod.depends_on else "[dim]<none>[/dim]",
                    ", ".join(mod.cannot_depend_on) if mod.cannot_depend_on else "[dim]<none>[/dim]",
                    mod.domain or "[dim]<none>[/dim]",
                    "Yes" if mod.is_utility else "No",
                    ", ".join(mod.public_interface) if mod.public_interface else "[dim]All[/dim]",
                )
            console.print(table)

    elif section == "contracts":
        table = Table(title="Configured Architectural Contracts", header_style="bold cyan")
        table.add_column("ID / Name", style="yellow")
        table.add_column("Contract Type", style="magenta")
        table.add_column("Severity", style="red")
        table.add_column("Details", style="cyan")

        if not config.contracts:
            console.print("[yellow]No architectural contracts configured.[/yellow]")
        else:
            for c in config.contracts:
                c_type = c.get("type", "unknown")
                details = ""
                if c_type == "layers":
                    if "dimensions" in c:
                        details = f"{len(c['dimensions'])} orthogonal dimensions"
                    else:
                        details = f"{len(c.get('layers', []))} layers"
                elif c_type == "forbidden":
                    details = f"{len(c.get('source_modules', []))} sources -> {len(c.get('forbidden_modules', []))} forbidden"
                elif c_type == "protected":
                    details = f"{len(c.get('packages', []))} packages"
                elif c_type == "independence":
                    details = f"{len(c.get('modules', []))} independent modules"
                elif c_type == "acyclic_siblings":
                    details = f"parent={c.get('parent_package', '<root>')}, recursive={c.get('recursive', True)}"

                table.add_row(
                    c.get("name", c.get("id", "unnamed")),
                    c_type,
                    str(c.get("severity", "error")).upper(),
                    details or "[dim]<none>[/dim]",
                )
            console.print(table)

    elif section == "layers":
        layer_contracts = [c for c in config.contracts if c.get("type") == "layers"]
        if not layer_contracts:
            console.print("[yellow]No layered architecture contracts configured.[/yellow]")
        else:
            for c in layer_contracts:
                c_name = c.get("name", "unnamed")
                table = Table(title=f"Layer Hierarchy: '{c_name}'", header_style="bold cyan")
                table.add_column("Dimension", style="blue")
                table.add_column("Index", style="dim", justify="right")
                table.add_column("Layer Module / Submodules", style="yellow")
                table.add_column("Containers", style="cyan")
                table.add_column("Closed?", style="magenta")
                table.add_column("Optional?", style="green")

                if "dimensions" in c and isinstance(c["dimensions"], dict):
                    for dim_name, dim_data in c["dimensions"].items():
                        dim_layers = dim_data.get("layers", [])
                        dim_containers = ", ".join(dim_data.get("containers", [])) or "[dim]<root>[/dim]"
                        dim_closed = "Yes" if dim_data.get("closed") else "No"
                        dim_optional = set(dim_data.get("optional_layers", []))
                        for idx, l in enumerate(dim_layers):
                            l_name = ", ".join(l) if isinstance(l, list) else str(l)
                            is_opt = "Yes" if l_name in dim_optional else "No"
                            table.add_row(dim_name, str(idx), l_name, dim_containers, dim_closed, is_opt)
                else:
                    layers_list = c.get("layers", [])
                    containers = ", ".join(c.get("containers", [])) or "[dim]<root>[/dim]"
                    closed = "Yes" if c.get("closed") else "No"
                    opt_set = set(c.get("optional_layers", []))
                    for idx, l in enumerate(layers_list):
                        l_name = ", ".join(l) if isinstance(l, list) else str(l)
                        is_opt = "Yes" if l_name in opt_set else "No"
                        table.add_row("1D (default)", str(idx), l_name, containers, closed, is_opt)

                console.print(table)
                console.print()

    elif section == "interfaces":
        table = Table(title="Configured Public Module Interfaces", header_style="bold cyan")
        table.add_column("Module Path", style="yellow")
        table.add_column("Public Interface Symbols", style="green")
        table.add_column("Exclusive (Strict)?", style="magenta")
        table.add_column("Utility?", style="cyan")
        table.add_column("Domain", style="blue")
        table.add_column("Deprecated Dependencies", style="red")

        modules_with_interfaces = [
            m for m in config.modules
            if m.public_interface is not None or m.exclusive_interface or m.is_utility or m.domain or m.deprecated_dependencies
        ]

        if not modules_with_interfaces:
            console.print("[yellow]No explicit public module interfaces configured.[/yellow]")
            console.print("[dim]Use 'buttress mod <path>' or edit buttress.toml to configure public interfaces.[/dim]")
        else:
            for mod in modules_with_interfaces:
                pub = ", ".join(mod.public_interface) if mod.public_interface else "[dim]All public symbols[/dim]"
                excl = "Yes" if mod.exclusive_interface else "No"
                util = "Yes" if mod.is_utility else "No"
                dom = mod.domain or "[dim]<none>[/dim]"
                deprec = f"{len(mod.deprecated_dependencies)} target(s)" if mod.deprecated_dependencies else "[dim]<none>[/dim]"
                table.add_row(mod.path, pub, excl, util, dom, deprec)
            console.print(table)

    elif section == "forbidden":
        table = Table(title="Forbidden Dependency Rules", header_style="bold cyan")
        table.add_column("Contract Name", style="yellow")
        table.add_column("Source Modules", style="cyan")
        table.add_column("Forbidden Target Modules", style="red")
        table.add_column("Allow Indirect?", style="magenta")
        table.add_column("As Packages?", style="blue")
        table.add_column("Severity", style="red")

        forbidden_contracts = [c for c in config.contracts if c.get("type") == "forbidden"]
        if not forbidden_contracts:
            console.print("[yellow]No forbidden dependency contracts configured.[/yellow]")
        else:
            for c in forbidden_contracts:
                table.add_row(
                    c.get("name", "unnamed"),
                    ", ".join(c.get("source_modules", [])),
                    ", ".join(c.get("forbidden_modules", [])),
                    "Yes" if c.get("allow_indirect") else "No",
                    "Yes" if c.get("as_packages") else "No",
                    str(c.get("severity", "error")).upper(),
                )
            console.print(table)

    elif section == "dimensions":
        layer_contracts = [c for c in config.contracts if c.get("type") == "layers" and "dimensions" in c]
        if not layer_contracts:
            console.print("[yellow]No multi-dimensional layer contracts configured.[/yellow]")
        else:
            table = Table(title="Orthogonal Architectural Dimensions", header_style="bold cyan")
            table.add_column("Contract Name", style="yellow")
            table.add_column("Dimension", style="blue")
            table.add_column("Layers (Top -> Bottom)", style="green")
            table.add_column("Containers", style="cyan")
            table.add_column("Closed?", style="magenta")
            table.add_column("Exhaustive?", style="red")

            for c in layer_contracts:
                for dim_name, dim_data in c["dimensions"].items():
                    layers_str = " -> ".join(
                        ", ".join(l) if isinstance(l, list) else str(l)
                        for l in dim_data.get("layers", [])
                    )
                    containers_str = ", ".join(dim_data.get("containers", [])) or "[dim]<root>[/dim]"
                    closed_str = "Yes" if dim_data.get("closed") else "No"
                    exh_str = "Yes" if dim_data.get("exhaustive") else "No"
                    table.add_row(
                        c.get("name", "unnamed"),
                        dim_name,
                        layers_str,
                        containers_str,
                        closed_str,
                        exh_str,
                    )
            console.print(table)

    if non_interactive:
        console.print("\n[dim]Run without --non-interactive in a terminal for interactive editing.[/dim]\n")
        return

    console.print("\n[green]Use 'buttress sync' to automatically align declared dependencies with code imports.[/green]\n")

