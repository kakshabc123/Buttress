"""Root CLI entrypoint and global option handling for Buttress.

Adheres strictly to CLI.md and ARCHITECTURE.md Layer 1.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from buttress.application.context import ApplicationContext
from buttress.cli.commands.architecture_cmd import architecture_group, diff_cmd
from buttress.cli.commands.baseline_cmd import baseline_group
from buttress.cli.commands.cache_cmd import cache_group
from buttress.cli.commands.check_cmd import check_cmd
from buttress.cli.commands.check_external_cmd import check_external_cmd
from buttress.cli.commands.config_cmd import config_group
from buttress.cli.commands.configure_cmd import configure_cmd
from buttress.cli.commands.deadcode_cmd import deadcode_group
from buttress.cli.commands.doctor_cmd import doctor_cmd
from buttress.cli.commands.explain_cmd import explain_cmd
from buttress.cli.commands.graph_cmd import graph_cmd
from buttress.cli.commands.init_cmd import init_cmd
from buttress.cli.commands.install_cmd import install_group
from buttress.cli.commands.map_cmd import map_cmd
from buttress.cli.commands.mod_cmd import mod_cmd
from buttress.cli.commands.report_cmd import report_cmd
from buttress.cli.commands.scan_cmd import scan_cmd
from buttress.cli.commands.show_cmd import show
from buttress.cli.commands.sync_cmd import sync_cmd
from buttress.cli.commands.test_cmd import test_cmd
from buttress.domain.exceptions import (
    ButtressError,
    ConfigurationError,
    SourceAnalysisError,
)
from buttress.version import __version__

console = Console()
err_console = Console(stderr=True)


@click.group(
    context_settings={"help_option_names": ["-h", "--help"]},
    invoke_without_command=True,
)
@click.option(
    "-c",
    "--config",
    "config_path",
    type=click.Path(exists=True, file_okay=True, dir_okay=False, path_type=Path),
    help="Path to buttress.toml or pyproject.toml configuration file.",
)
@click.option(
    "-r",
    "--root",
    "project_root",
    type=click.Path(exists=True, file_okay=False, dir_okay=True, path_type=Path),
    default=Path.cwd,
    help="Project root directory (defaults to current working directory).",
)
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    help="Enable verbose output and diagnostic logging.",
)
@click.option(
    "-q",
    "--quiet",
    is_flag=True,
    help="Suppress non-essential output; only show violations or fatal errors.",
)
@click.option(
    "--no-cache",
    is_flag=True,
    help="Bypass and do not write to the analysis cache.",
)
@click.option(
    "--cache-dir",
    type=click.Path(file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help="Custom directory for cache artifacts (defaults to .buttress/cache).",
)
@click.version_option(
    version=__version__,
    prog_name="buttress",
    message="%(prog)s version %(version)s",
)
@click.pass_context
def cli(
    ctx: click.Context,
    config_path: Optional[Path],
    project_root: Path,
    verbose: bool,
    quiet: bool,
    no_cache: bool,
    cache_dir: Optional[Path],
) -> None:
    """Buttress — Enterprise-grade Python architecture analysis and enforcement."""
    app_context = ApplicationContext(
        project_root=project_root,
        config_path=config_path,
        cache_dir=cache_dir or (project_root / ".buttress" / "cache"),
        cache_enabled=not no_cache,
        verbose=verbose,
        quiet=quiet,
    )
    ctx.obj = app_context

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


# Register all subcommands
cli.add_command(init_cmd)
cli.add_command(install_group)
cli.add_command(configure_cmd)
cli.add_command(scan_cmd)
cli.add_command(check_cmd)
cli.add_command(explain_cmd)
cli.add_command(report_cmd)
cli.add_command(map_cmd)
cli.add_command(graph_cmd)
cli.add_command(sync_cmd)
cli.add_command(mod_cmd)
cli.add_command(check_external_cmd)
cli.add_command(baseline_group)
cli.add_command(test_cmd)
cli.add_command(deadcode_group)
cli.add_command(config_group)
cli.add_command(architecture_group)
cli.add_command(diff_cmd)
cli.add_command(cache_group)
cli.add_command(doctor_cmd)
cli.add_command(show)


def main() -> None:
    """Executable main wrapper with graceful error formatting and standard exit codes."""
    try:
        cli()
    except ConfigurationError as exc:
        err_console.print(f"[bold red]Configuration Error:[/bold red] {exc.message}")
        if exc.remediation:
            err_console.print(f"[yellow]Remediation:[/yellow] {exc.remediation}")
        sys.exit(3)
    except SourceAnalysisError as exc:
        err_console.print(f"[bold red]Analysis Error:[/bold red] {exc.message}")
        if exc.remediation:
            err_console.print(f"[yellow]Remediation:[/yellow] {exc.remediation}")
        sys.exit(4)
    except ButtressError as exc:
        err_console.print(f"[bold red]Operational Error [{exc.error_code}]:[/bold red] {exc.message}")
        if exc.remediation:
            err_console.print(f"[yellow]Remediation:[/yellow] {exc.remediation}")
        sys.exit(5)
    except Exception as exc:
        err_console.print(f"[bold red]Unexpected Internal Failure:[/bold red] {exc}")
        sys.exit(5)
