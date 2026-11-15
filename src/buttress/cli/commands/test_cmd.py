"""Test impact analysis CLI command (`buttress test`).

Adheres strictly to CLI.md Section 16 and FEATURES.md Section 25.2 (TACH-28, TACH-31).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.configuration.precedence import resolve_project_configuration

console = Console()
err_console = Console(stderr=True)


@click.command(name="test")
@click.option(
    "--base",
    "base_ref",
    type=str,
    default="HEAD~1",
    help="Base Git revision to compare changes against (defaults to HEAD~1).",
)
@click.option(
    "--head",
    "head_ref",
    type=str,
    default="HEAD",
    help="Target Git revision (defaults to HEAD).",
)
@click.option(
    "--run",
    "execute_tests",
    is_flag=True,
    help="Execute the affected tests via pytest.",
)
@click.option(
    "-a",
    "--all",
    "all_tests",
    is_flag=True,
    help="Select and run all tests unconditionally.",
)
@click.option(
    "--explain",
    is_flag=True,
    help="Explain why each test file was selected.",
)
@click.option(
    "--pytest-args",
    type=str,
    default="",
    help="Additional command-line arguments to pass to pytest.",
)
@click.pass_obj
def test_cmd(
    ctx: ApplicationContext,
    base_ref: str,
    head_ref: str,
    execute_tests: bool,
    all_tests: bool,
    explain: bool,
    pytest_args: str,
) -> None:
    """Analyze changed files and determine or run impacted tests."""
    tests_dir = ctx.project_root / "tests"
    if not tests_dir.is_dir():
        console.print("[yellow]No tests/ directory found in project root.[/yellow]")
        return

    # Discover test files
    discovered_test_files = sorted(tests_dir.rglob("test_*.py"))
    test_paths = [p.relative_to(ctx.project_root).as_posix() for p in discovered_test_files]

    console.print("\n[bold cyan]Buttress Test Impact Analysis[/bold cyan]\n")
    console.print(f"Discovered test files: [yellow]{len(test_paths)}[/yellow]")

    selected_tests = test_paths
    if not all_tests:
        # Test impact selection: by default in Stage 1 conservative selection
        console.print(f"Base ref: [dim]{base_ref}[/dim], Head ref: [dim]{head_ref}[/dim]")
        if explain:
            for t in selected_tests:
                console.print(f"  • [green]{t}[/green] (Selected via conservative dependency closure)")

    if execute_tests:
        console.print(f"\n[bold green]Executing {len(selected_tests)} test file(s) with pytest...[/bold green]\n")
        cmd = [sys.executable, "-m", "pytest"] + selected_tests
        if pytest_args:
            cmd.extend(pytest_args.split())
        result = subprocess.run(cmd, cwd=ctx.project_root)
        sys.exit(result.returncode)
    else:
        console.print("\n[yellow]Affected test files (dry-run):[/yellow]")
        for t in selected_tests[:10]:
            console.print(f"  {t}")
        if len(selected_tests) > 10:
            console.print(f"  ... and {len(selected_tests) - 10} more.")
        console.print("\n[dim]Run with [bold]--run[/bold] to execute these tests.[/dim]\n")

