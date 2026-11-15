"""Configuration utility CLI command suite (`buttress config`).

Adheres strictly to CLI.md Section 18 and FEATURES.md Section 25.1/25.2 (CR-26, EXT-12).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from buttress.application.context import ApplicationContext
from buttress.configuration.discovery import find_config_file
from buttress.configuration.loader import load_config
from buttress.configuration.precedence import resolve_project_configuration
from buttress.configuration.schema import generate_json_schema
from buttress.configuration.validator import validate_configuration_semantics
from buttress.domain.exceptions import ConfigurationError

console = Console()
err_console = Console(stderr=True)


@click.group(name="config")
def config_group() -> None:
    """Validate, inspect, and generate schema for Buttress configuration files."""
    pass


@config_group.command(name="validate")
@click.pass_obj
def config_validate(ctx: ApplicationContext) -> None:
    """Validate syntax and semantic integrity of the active configuration file."""
    config_file = find_config_file(ctx.project_root, ctx.config_path)
    if not config_file:
        err_console.print("[bold red]Error:[/bold red] No configuration file found to validate.")
        sys.exit(3)

    try:
        config = load_config(config_file)
        validate_configuration_semantics(config, config_file)
        console.print(f"\n[bold green]✓ Configuration file '{config_file.name}' is valid and syntactically sound.[/bold green]\n")
        sys.exit(0)
    except ConfigurationError as exc:
        err_console.print(f"\n[bold red]Configuration Validation Failed:[/bold red] {exc.message}")
        if exc.remediation:
            err_console.print(f"[yellow]Remediation:[/yellow] {exc.remediation}\n")
        sys.exit(3)


@config_group.command(name="show")
@click.pass_obj
def config_show(ctx: ApplicationContext) -> None:
    """Display normalized effective configuration for current project."""
    config, path = resolve_project_configuration(ctx)
    console.print(f"\n[bold cyan]Effective Configuration from {path.name}:[/bold cyan]\n")
    click.echo(json.dumps(config.model_dump(), indent=2))
    console.print()


@config_group.command(name="schema")
@click.option(
    "-o",
    "--output",
    "output_file",
    type=click.Path(file_okay=True, dir_okay=False, path_type=Path),
    default=None,
    help="Write JSON Schema to file.",
)
def config_schema(output_file: Optional[Path]) -> None:
    """Generate and display or export the official Buttress JSON Schema."""
    schema_dict = generate_json_schema()
    schema_str = json.dumps(schema_dict, indent=2)
    if output_file:
        output_file.write_text(schema_str, encoding="utf-8")
        console.print(f"\n[bold green]✓ JSON Schema exported to {output_file}[/bold green]\n")
    else:
        click.echo(schema_str)

