"""Diagnostics and reporting application service.

Coordinates formatting of findings, summaries, graph exports, dependency maps,
and explain queries across Terminal, Plain text, JSON, SARIF, DOT, and Mermaid.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Sequence

from rich.console import Console
from rich.markup import escape
from rich.table import Table

from buttress.domain.contract import EvaluationSummary
from buttress.domain.finding import Finding, Severity
from buttress.domain.graph import DependencyGraph
from buttress.infrastructure.exporters.dot import export_graphviz_dot
from buttress.infrastructure.exporters.json_export import (
    export_report_json,
)
from buttress.infrastructure.exporters.mermaid import export_mermaid
from buttress.infrastructure.exporters.sarif import export_sarif


class ReportService:
    """Application service for rendering architectural diagnostics and exports."""

    def __init__(self, console: Optional[Console] = None) -> None:
        self.console = console or Console()

    def print_terminal_report(
        self,
        findings: Sequence[Finding],
        summary: EvaluationSummary,
        *,
        verbose: bool = False,
        quiet: bool = False,
    ) -> None:
        """Render rich colored terminal report of contract evaluation results."""
        if not findings:
            if quiet:
                return
            self.console.print("\n[bold green]✓ All architectural contracts passed successfully![/bold green]")
            self.console.print(
                f"[dim]Evaluated {summary.total_contracts} contract(s) in {summary.total_execution_time_seconds:.2f}s.[/dim]\n"
            )
            return

        self.console.print(f"\n[bold red]✗ Architectural violations detected ({len(findings)} finding(s)):[/bold red]\n")

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Severity", width=10)
        table.add_column("Rule", style="cyan", width=22)
        table.add_column("Location", style="yellow")
        table.add_column("Message")

        for f in findings:
            sev_style = "bold red" if f.severity == Severity.ERROR else "yellow"
            loc_str = f.formatted_location or "<project>"
            table.add_row(
                f"[{sev_style}]{f.severity.value.upper()}[/{sev_style}]",
                escape(f.rule_name),
                escape(loc_str),
                escape(f.message),
            )

        self.console.print(table)

        # Print remediation guidance for errors
        if verbose:
            for f in findings:
                if f.guidance or f.import_chain:
                    self.console.print(f"\n[bold underline]{escape(f.rule_name)}[/bold underline]")
                    if f.import_chain:
                        self.console.print(f"  [cyan]Chain:[/cyan] {escape(' -> '.join(f.import_chain))}")
                    if f.guidance:
                        self.console.print(f"  [green]Remediation:[/green] {escape(f.guidance)}")
                    if f.rationale:
                        self.console.print(f"  [dim]Rationale: {escape(f.rationale)}[/dim]")

        self.console.print(
            f"\n[bold red]Summary:[/bold red] {summary.failed_contracts}/{summary.total_contracts} contract(s) failed. "
            f"Execution time: {summary.total_execution_time_seconds:.2f}s.\n"
        )

    def format_plain_text(self, findings: Sequence[Finding]) -> str:
        """Format findings in standard grep/editor-compatible format: file:line:col: [severity] rule: message."""
        if not findings:
            return "No architectural violations detected.\n"
        lines = []
        for f in findings:
            loc = f.formatted_location or "<unknown>"
            lines.append(f"{loc}: [{f.severity.value}] {f.rule_name}: {f.message}")
        return "\n".join(lines) + "\n"

    def format_json(self, findings: Sequence[Finding], summary: EvaluationSummary) -> str:
        """Generate JSON report string."""
        return export_report_json(findings, summary)

    def format_sarif(self, findings: Sequence[Finding]) -> str:
        """Generate SARIF 2.1.0 string."""
        return export_sarif(findings)

    def format_github(
        self,
        findings: Sequence[Finding],
        project_root: Optional[Path] = None,
    ) -> str:
        """Format findings into GitHub Actions workflow command annotations."""
        from buttress.integrations.github_actions import format_github_annotations

        return format_github_annotations(findings, project_root)

    def format_dot(self, graph: DependencyGraph) -> str:
        """Generate DOT string."""
        return export_graphviz_dot(graph)

    def format_mermaid(self, graph: DependencyGraph) -> str:
        """Generate Mermaid string."""
        return export_mermaid(graph)

    def explain_relationship(
        self,
        graph: DependencyGraph,
        source: str,
        target: str,
    ) -> str:
        """Explain why a dependency relationship exists by finding the shortest import chain."""
        chain = graph.find_shortest_chain(source, target)
        if not chain:
            return f"No dependency relationship found from '{source}' to '{target}'."

        steps = []
        for i in range(len(chain) - 1):
            s = chain[i]
            t = chain[i + 1]
            edge = graph.get_edge(s, t)
            count_str = f" ({edge.count} import(s))" if edge else ""
            loc_str = f" at {edge.sites[0].location.format_coordinates()}" if edge and edge.sites else ""
            steps.append(f"  {i+1}. '{s}' imports '{t}'{count_str}{loc_str}")

        header = f"Dependency Chain from '{source}' to '{target}' (length {len(chain)-1}):\n"
        return header + "\n".join(steps)

    def generate_dependency_map(
        self,
        graph: DependencyGraph,
    ) -> dict[str, Any]:
        """Generate JSON dependency map representation."""
        modules_map: dict[str, Any] = {}
        for mod in sorted(graph.nodes):
            deps = sorted(graph.direct_dependencies(mod))
            dependents = sorted(graph.direct_dependents(mod))
            modules_map[mod] = {
                "dependencies": deps,
                "dependents": dependents,
                "dependencies_count": len(deps),
                "dependents_count": len(dependents),
            }
        return {
            "total_modules": graph.node_count,
            "total_edges": graph.edge_count,
            "modules": modules_map,
        }

