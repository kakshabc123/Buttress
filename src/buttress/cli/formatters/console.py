"""Rich terminal trees and visual layer hierarchy formatters."""

from __future__ import annotations

from typing import Optional, Sequence

from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.tree import Tree


def _format_layer_item(layer: str | Sequence[str]) -> str:
    """Format a layer entry that may be a single module or a sibling group."""
    if isinstance(layer, str):
        return layer
    return f"[{', '.join(str(item) for item in layer)}]"


def build_layer_tree(
    layers: Sequence[str | Sequence[str]],
    containers: Optional[Sequence[str]] = None,
    rule_name: str = "Layer Hierarchy",
) -> Tree:
    """Build a Rich Tree depicting ordered layers and permissible dependency directions."""
    container_info = f" in {', '.join(containers)}" if containers else ""
    root = Tree(f"[bold cyan]{escape(rule_name)}[/bold cyan][dim]{escape(container_info)}[/dim]")

    for idx, layer in enumerate(layers):
        layer_num = idx + 1
        allowed_targets = [escape(_format_layer_item(item)) for item in layers[idx + 1 :]]
        if allowed_targets:
            desc = f"[dim](can import: [green]{', '.join(allowed_targets)}[/green])[/dim]"
        else:
            desc = "[dim](base layer: cannot import higher layers)[/dim]"

        root.add(
            f"[bold yellow][Layer {layer_num}][/bold yellow] "
            f"[bold white]{escape(_format_layer_item(layer))}[/bold white] {desc}"
        )

    return root


def render_layer_tree_text(
    layers: Sequence[str | Sequence[str]],
    containers: Optional[Sequence[str]] = None,
    rule_name: str = "Layer Hierarchy",
) -> str:
    """Render ASCII/plain text representation of layer hierarchy."""
    console = Console(record=True, color_system=None, width=100)
    tree = build_layer_tree(layers, containers, rule_name)
    console.print(tree)
    return console.export_text()


def print_layer_tree(
    console: Console,
    layers: Sequence[str | Sequence[str]],
    containers: Optional[Sequence[str]] = None,
    rule_name: str = "Layer Hierarchy",
) -> None:
    """Print styled layer tree directly to Rich console."""
    tree = build_layer_tree(layers, containers, rule_name)
    console.print(Panel(tree, title="[bold]Architecture Layers[/bold]", border_style="cyan"))

