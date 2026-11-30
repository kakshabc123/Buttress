"""Root CLI entrypoint and global option handling for Buttress."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Optional, Sequence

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
from buttress.cli.commands.contracts_cmd import contracts_group
from buttress.cli.commands.deadcode_cmd import deadcode_group
from buttress.cli.commands.doctor_cmd import doctor_cmd
from buttress.cli.commands.explain_cmd import explain_cmd
from buttress.cli.commands.fix_cmd import fix_cmd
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
    ContractEvaluationError,
    ContractViolationError,
    GraphError,
    InfrastructureError,
    ResolutionError,
    SourceAnalysisError,
)
from buttress.version import __version__

console = Console()
err_console = Console(stderr=True)


def _get_exit_code_and_title(exc: ButtressError) -> tuple[int, str]:
    if isinstance(exc, ConfigurationError):
        return 3, "Configuration Error"
    elif isinstance(exc, ContractViolationError):
        return 1, "Architectural Violation"
    elif isinstance(exc, (SourceAnalysisError, ResolutionError, GraphError, ContractEvaluationError)):
        return 4, "Analysis Error"
    elif isinstance(exc, InfrastructureError):
        return 5, "Operational Error"
    else:
        return 5, "Operational Error"


def _handle_buttress_error(exc: ButtressError, verbose: bool = False) -> None:
    exit_code, title = _get_exit_code_and_title(exc)
    err_console.print(f"[bold red]{title} [{exc.error_code}]:[/bold red] {exc.message}")
    if exc.resource:
        err_console.print(f"[dim]Resource:[/dim] {exc.resource}")
    if exc.remediation:
        err_console.print(f"[yellow]Remediation:[/yellow] {exc.remediation}")
    if verbose:
        import traceback
        err_console.print("\n[dim]Diagnostic Traceback:[/dim]")
        traceback.print_exc(file=sys.stderr)
    raise click.exceptions.Exit(exit_code)


def _handle_unexpected_error(exc: Exception, verbose: bool = False) -> None:
    err_console.print(f"[bold red]Unexpected Internal Failure:[/bold red] {exc}")
    if verbose:
        import traceback
        err_console.print("\n[dim]Diagnostic Traceback:[/dim]")
        traceback.print_exc(file=sys.stderr)
    else:
        err_console.print("[dim]Run with -v / --verbose for diagnostic traceback.[/dim]")
    raise click.exceptions.Exit(5)


def _reorder_global_args(args: Optional[Sequence[str]]) -> Optional[list[str]]:
    """Reorder global root arguments that appear after subcommands to the front.

    Allows standard CLI invocations such as `buttress check --root ./path`
    as well as `buttress --root ./path check`.
    """
    if args is None:
        args = sys.argv[1:]
    if not args:
        return list(args)

    global_options_with_value = {"--root", "-r", "--config", "-c", "--cache-dir", "--profile"}
    global_flags = {"--verbose", "-v", "--quiet", "-q", "--no-cache"}

    extracted: list[str] = []
    remaining: list[str] = []
    i = 0
    # Keep leading options that are already before the first non-option subcommand
    while i < len(args) and args[i].startswith("-"):
        arg = args[i]
        remaining.append(arg)
        if arg in global_options_with_value and i + 1 < len(args):
            i += 1
            remaining.append(args[i])
        i += 1

    # We reached the first subcommand or end of args
    while i < len(args):
        arg = args[i]
        if arg in global_options_with_value and i + 1 < len(args):
            extracted.extend([arg, args[i + 1]])
            i += 2
        elif any(arg.startswith(opt + "=") for opt in global_options_with_value):
            extracted.append(arg)
            i += 1
        elif arg in global_flags:
            extracted.append(arg)
            i += 1
        else:
            remaining.append(arg)
            i += 1

    return extracted + remaining


class ButtressCLI(click.Group):
    """Custom Click Group that intercepts Buttress and system exceptions and maps them to standard exit codes."""

    def invoke(self, ctx: click.Context) -> Any:
        try:
            return super().invoke(ctx)
        except click.exceptions.Exit:
            raise
        except click.exceptions.Abort:
            raise
        except click.ClickException:
            raise
        except ButtressError as exc:
            verbose = False
            if ctx.obj and hasattr(ctx.obj, "verbose"):
                verbose = ctx.obj.verbose
            _handle_buttress_error(exc, verbose=verbose)
        except KeyboardInterrupt:
            err_console.print("\n[yellow]Execution interrupted by user.[/yellow]")
            raise click.exceptions.Exit(130) from None
        except Exception as exc:
            verbose = False
            if ctx.obj and hasattr(ctx.obj, "verbose"):
                verbose = ctx.obj.verbose
            _handle_unexpected_error(exc, verbose=verbose)

    def main(
        self,
        args: Optional[Any] = None,
        prog_name: Optional[str] = None,
        complete_var: Optional[str] = None,
        standalone_mode: bool = True,
        **extra: Any,
    ) -> Any:
        reordered_args = _reorder_global_args(args)
        try:
            return super().main(
                args=reordered_args,
                prog_name=prog_name,
                complete_var=complete_var,
                standalone_mode=standalone_mode,
                **extra,
            )
        except click.exceptions.Exit:
            raise
        except click.exceptions.Abort:
            if not standalone_mode:
                raise
            sys.exit(1)
        except click.ClickException as exc:
            if not standalone_mode:
                raise
            exc.show(file=sys.stderr)
            sys.exit(exc.exit_code)
        except ButtressError as exc:
            if not standalone_mode:
                raise
            _handle_buttress_error(exc, verbose=False)
        except KeyboardInterrupt:
            if not standalone_mode:
                raise
            err_console.print("\n[yellow]Execution interrupted by user.[/yellow]")
            sys.exit(130)
        except Exception as exc:
            if not standalone_mode:
                raise
            _handle_unexpected_error(exc, verbose=False)


@click.group(
    cls=ButtressCLI,
    context_settings={"help_option_names": ["-h", "--help"]},
    invoke_without_command=True,
)
@click.option(
    "-c",
    "--config",
    "config_path",
    type=click.Path(file_okay=True, dir_okay=False, path_type=Path),
    help="Path to buttress.toml or pyproject.toml configuration file.",
)
@click.option(
    "--profile",
    "profile_name",
    type=str,
    default=None,
    help="Activate a named [profiles.<name>] configuration override profile.",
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
    profile_name: Optional[str],
    project_root: Path,
    verbose: bool,
    quiet: bool,
    no_cache: bool,
    cache_dir: Optional[Path],
) -> None:
    """Buttress — Enterprise-grade Python architecture analysis and enforcement."""
    if profile_name is not None and not profile_name.strip():
        raise ConfigurationError(
            "Configuration profile name cannot be empty.",
            remediation="Specify a valid profile name via --profile NAME, or omit the flag.",
        )

    resolved_root = project_root.resolve()
    if config_path is None:
        resolved_config = None
    elif config_path.is_absolute():
        resolved_config = config_path
    else:
        resolved_config = config_path.resolve() if config_path.exists() else (resolved_root / config_path).resolve()
    app_context = ApplicationContext(
        project_root=resolved_root,
        config_path=resolved_config,
        profile=profile_name.strip() if profile_name is not None else None,
        cache_dir=cache_dir or (resolved_root / ".buttress" / "cache"),
        cache_dir_explicit=cache_dir is not None,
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
cli.add_command(fix_cmd)
cli.add_command(mod_cmd)
cli.add_command(check_external_cmd)
cli.add_command(baseline_group)
cli.add_command(test_cmd)
cli.add_command(deadcode_group)
cli.add_command(config_group)
cli.add_command(architecture_group)
cli.add_command(diff_cmd)
cli.add_command(cache_group)
cli.add_command(contracts_group)
cli.add_command(doctor_cmd)
cli.add_command(show)

from buttress.server.api.metadata import register_cli_root  # noqa: E402

register_cli_root(cli)


def main() -> None:
    """Executable main wrapper with graceful error formatting and standard exit codes."""
    cli()
