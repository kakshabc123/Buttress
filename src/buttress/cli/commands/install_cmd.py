"""Installation and environment integration CLI commands (`buttress install`).

Provides automated setup for developer tooling such as pre-commit hooks.
Adheres strictly to CLI.md and INTEGRATIONS.md Section 4.7.
"""

from __future__ import annotations

import click
from rich.console import Console

from buttress.application.context import ApplicationContext
from buttress.integrations.pre_commit import install_pre_commit_hook

console = Console()
err_console = Console(stderr=True)


@click.group(name="install")
def install_group() -> None:
    """Install and configure developer ecosystem integrations."""
    pass


@install_group.command(name="pre-commit")
@click.option(
    "--force",
    is_flag=True,
    help="Force update even if Buttress is already configured in .pre-commit-config.yaml.",
)
@click.pass_obj
def install_pre_commit_cmd(ctx: ApplicationContext, force: bool) -> None:
    """Install Buttress architecture check into local .pre-commit-config.yaml."""
    success, msg = install_pre_commit_hook(ctx.project_root, force=force)
    if success:
        console.print(f"[bold green]Success:[/bold green] {msg}")
    else:
        if "already configured" in msg:
            console.print(f"[yellow]Notice:[/yellow] {msg}")
        else:
            err_console.print(f"[bold red]Installation Error:[/bold red] {msg}")
            raise click.Abort()

