"""Architecture auto-remediation CLI command (`buttress fix`).

Provides interactive and automated preview, application, and rollback of architectural repairs.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from buttress.api.project import Project
from buttress.application.context import ApplicationContext
from buttress.remediation.models import FixabilityStatus, RemediationScope, VerificationStatus

console = Console()
err_console = Console(stderr=True)


@click.command(name="fix")
@click.option(
    "--list",
    "list_mode",
    is_flag=True,
    help="List all active violations with their fixability classification.",
)
@click.option(
    "--preview",
    is_flag=True,
    help="Preview proposed source code modifications and unified diffs without modifying files.",
)
@click.option(
    "--apply",
    is_flag=True,
    help="Apply approved remediation modifications to source files.",
)
@click.option(
    "--all",
    "all_mode",
    is_flag=True,
    help="Target all non-conflicting automatically fixable violations across the selected scope.",
)
@click.option(
    "--scope",
    type=click.Choice(["project", "file", "contract"], case_sensitive=False),
    default="project",
    help="Scope filter for remediation planning (defaults to project).",
)
@click.option(
    "--file",
    "file_filter",
    type=str,
    default=None,
    help="Restrict remediation to violations within a specific source file.",
)
@click.option(
    "--contract",
    "contract_filter",
    type=str,
    default=None,
    help="Restrict remediation to violations of a specific contract name.",
)
@click.option(
    "--rule",
    "rule_filter",
    type=str,
    default=None,
    help="Restrict remediation to a specific remediation rule ID.",
)
@click.option(
    "-y",
    "--yes",
    is_flag=True,
    help="Non-interactive mode; bypass interactive approval prompt.",
)
@click.option(
    "--history",
    is_flag=True,
    help="Display audit history of previously applied remediation transactions.",
)
@click.option(
    "--undo",
    type=str,
    default=None,
    help="Rollback an applied remediation transaction by transaction ID.",
)
@click.pass_obj
def fix_cmd(
    app_ctx: ApplicationContext,
    list_mode: bool,
    preview: bool,
    apply: bool,
    all_mode: bool,
    scope: str,
    file_filter: Optional[str],
    contract_filter: Optional[str],
    rule_filter: Optional[str],
    yes: bool,
    history: bool,
    undo: Optional[str],
) -> None:
    """Preview, apply, or undo architectural repairs for contract violations."""
    project = Project.open(root=app_ctx.project_root, config=app_ctx.config_path)

    # 1. Handle Undo Mode
    if undo:
        console.print(f"[bold cyan]Rolling back remediation transaction:[/bold cyan] {undo}")
        try:
            record, verif = project.rollback_remediation(undo)
            console.print(f"[bold green]Rollback successful:[/bold green] Restored {len(record.modified_files)} file(s).")
            for f in record.modified_files:
                console.print(f"  [dim]- Restored:[/dim] {f}")
            console.print(f"[dim]{verif.message}[/dim]")
            sys.exit(0)
        except Exception as exc:
            err_console.print(f"[bold red]Rollback failed:[/bold red] {exc}")
            sys.exit(1)

    # 2. Handle History Mode
    if history:
        records = project.get_remediation_history()
        if not records:
            console.print("[dim]No remediation transactions found in project history.[/dim]")
            sys.exit(0)

        table = Table(title="Remediation Transaction History", show_header=True, header_style="bold magenta")
        table.add_column("Transaction ID", style="cyan")
        table.add_column("Scope")
        table.add_column("Files Modified", justify="right")
        table.add_column("Proposals", justify="right")
        table.add_column("Status")

        for r in records:
            status_style = "red" if r.rolled_back else "green"
            status_text = "Rolled Back" if r.rolled_back else "Active"
            table.add_row(
                r.tx_id,
                r.scope,
                str(len(r.modified_files)),
                str(len(r.applied_proposals)),
                f"[{status_style}]{status_text}[/{status_style}]",
            )

        console.print(table)
        sys.exit(0)

    # 3. Compute Remediation Plan
    plan = project.evaluate_remediations(
        scope=scope,
        file_filter=file_filter,
        contract_filter=contract_filter,
        rule_filter=rule_filter,
    )

    if not plan.proposals:
        console.print("[bold green]Zero active architectural violations requiring remediation.[/bold green]")
        sys.exit(0)

    # 4. Handle List Mode
    if list_mode or (not preview and not apply and not all_mode):
        table = Table(title=f"Architectural Remediation Inventory ({len(plan.proposals)} violations)", show_header=True)
        table.add_column("Violation ID", style="dim")
        table.add_column("Contract", style="bold")
        table.add_column("Fixability")
        table.add_column("Proposed Action")
        table.add_column("Location", style="blue")

        for p in plan.proposals:
            if p.fixability == FixabilityStatus.AUTOMATIC:
                fix_style = "[bold green]Automatic[/bold green]"
            elif p.fixability == FixabilityStatus.REQUIRES_INPUT:
                fix_style = "[bold yellow]User Input[/bold yellow]"
            elif p.fixability == FixabilityStatus.BLOCKED:
                fix_style = "[bold red]Blocked[/bold red]"
            else:
                fix_style = "[dim]Manual[/dim]"

            table.add_row(
                p.finding_id,
                p.rule_name,
                fix_style,
                p.explanation,
                p.file_path or "(none)",
            )

        console.print(table)
        console.print(
            f"\n[bold]{len(plan.eligible_proposals)}[/bold] violation(s) automatically fixable across "
            f"[bold]{plan.total_files}[/bold] file(s)."
        )
        if not preview and not apply:
            console.print("[dim]Use --preview to inspect diffs, or --apply / --all to execute repairs.[/dim]")
        if not preview and not apply:
            sys.exit(0)

    # 5. Handle Preview Mode
    if preview or apply or all_mode:
        eligible = plan.eligible_proposals
        if not eligible:
            console.print("[yellow]No automatically fixable violations found in the selected scope.[/yellow]")
            sys.exit(0)

        console.print(f"\n[bold cyan]Proposed Architectural Fixes ({len(eligible)} eligible):[/bold cyan]\n")

        for p in eligible:
            panel_title = f"{p.rule_name} -> {p.file_path}"
            console.print(Panel(f"[bold]{p.explanation}[/bold]\nSafety: [green]{p.safety.value}[/green]", title=panel_title))
            if p.diff and p.diff.unified_diff:
                syntax = Syntax(p.diff.unified_diff, "diff", theme="monokai", line_numbers=False)
                console.print(syntax)
                console.print(f"[dim]Lines Added: +{p.diff.added_lines} | Lines Removed: -{p.diff.removed_lines}[/dim]\n")

        if plan.has_conflicts:
            console.print("[bold red]Warnings / Conflicts Detected:[/bold red]")
            for c in plan.conflicts:
                console.print(f"  [red]![/red] {c}")

        # If preview only, stop here
        if preview and not apply and not all_mode:
            console.print("\n[dim]Run with --apply or --all to execute these modifications.[/dim]")
            sys.exit(0)

    # 6. Handle Apply / Fix All
    if apply or all_mode:
        eligible = plan.eligible_proposals
        if not eligible:
            console.print("[yellow]No eligible modifications to apply.[/yellow]")
            sys.exit(0)

        if not yes:
            confirmed = click.confirm(
                f"Apply {len(eligible)} architectural repair(s) across {plan.total_files} file(s)?",
                default=False,
            )
            if not confirmed:
                console.print("[yellow]Remediation cancelled by user. No files were modified.[/yellow]")
                sys.exit(0)

        console.print(f"[bold green]Applying {len(eligible)} modification(s) atomically...[/bold green]")
        try:
            record, verif = project.apply_remediations(plan=plan)
            console.print(f"\n[bold green]Transaction applied:[/bold green] {record.tx_id}")
            console.print(f"Modified files ({len(record.modified_files)}):")
            for f in record.modified_files:
                console.print(f"  [green]+[/green] {f}")

            # Verification Report
            if verif.status == VerificationStatus.SUCCESS:
                console.print(f"\n[bold green]Verification Passed:[/bold green] {verif.message}")
            elif verif.status == VerificationStatus.PARTIAL:
                console.print(f"\n[bold yellow]Verification Partial:[/bold yellow] {verif.message}")
            else:
                console.print(f"\n[bold red]Verification Alert [{verif.status.value}]:[/bold red] {verif.message}")

            if verif.new_violations:
                console.print(f"[bold red]New Violations Introduced ({len(verif.new_violations)}):[/bold red]")
                for nv in verif.new_violations:
                    console.print(f"  [red]-[/red] {nv.get('rule_name')}: {nv.get('message')}")

            console.print(f"\n[dim]Use 'buttress fix --undo {record.tx_id}' to safely revert this operation.[/dim]")
            sys.exit(0 if verif.status == VerificationStatus.SUCCESS else 1)

        except Exception as exc:
            err_console.print(f"[bold red]Remediation execution failed:[/bold red] {exc}")
            sys.exit(1)
