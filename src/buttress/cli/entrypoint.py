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
from buttress.domain.exceptions import ButtressError, ConfigurationError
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
    # Build application context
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


def main() -> None:
    """Executable main wrapper with graceful error formatting."""
    try:
        cli()
    except ConfigurationError as exc:
        err_console.print(f"[bold red]Configuration Error:[/bold red] {exc.message}")
        if exc.remediation:
            err_console.print(f"[yellow]Remediation:[/yellow] {exc.remediation}")
        sys.exit(2)
    except ButtressError as exc:
        err_console.print(f"[bold red]Error [{exc.error_code}]:[/bold red] {exc.message}")
        if exc.remediation:
            err_console.print(f"[yellow]Remediation:[/yellow] {exc.remediation}")
        sys.exit(3)
    except Exception as exc:
        err_console.print(f"[bold red]Unexpected Internal Failure:[/bold red] {exc}")
        sys.exit(3)

