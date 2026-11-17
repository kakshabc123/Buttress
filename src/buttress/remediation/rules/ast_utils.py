"""AST utilities for analyzing symbol references, usage scopes, and type annotations."""

from __future__ import annotations

import ast
from typing import Optional, Set


class SymbolUsageVisitor(ast.NodeVisitor):
    """Inspects AST to determine where and how a symbol is referenced."""

    def __init__(self, target_symbol: str) -> None:
        self.target_symbol = target_symbol
        self.total_references = 0
        self.runtime_references = 0
        self.annotation_references = 0
        self._in_annotation = False

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value:
            self.visit(node.value)
        self._in_annotation = True
        self.visit(node.annotation)
        self._in_annotation = False

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        # Check returns annotation
        if node.returns:
            self._in_annotation = True
            self.visit(node.returns)
            self._in_annotation = False

        # Check argument annotations
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            if arg.annotation:
                self._in_annotation = True
                self.visit(arg.annotation)
                self._in_annotation = False
        if node.args.vararg and node.args.vararg.annotation:
            self._in_annotation = True
            self.visit(node.args.vararg.annotation)
            self._in_annotation = False
        if node.args.kwarg and node.args.kwarg.annotation:
            self._in_annotation = True
            self.visit(node.args.kwarg.annotation)
            self._in_annotation = False

        # Visit decorators and body as runtime
        for dec in node.decorator_list:
            self.visit(dec)
        for stmt in node.body:
            self.visit(stmt)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        # Same as FunctionDef
        if node.returns:
            self._in_annotation = True
            self.visit(node.returns)
            self._in_annotation = False
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            if arg.annotation:
                self._in_annotation = True
                self.visit(arg.annotation)
                self._in_annotation = False
        if node.args.vararg and node.args.vararg.annotation:
            self._in_annotation = True
            self.visit(node.args.vararg.annotation)
            self._in_annotation = False
        if node.args.kwarg and node.args.kwarg.annotation:
            self._in_annotation = True
            self.visit(node.args.kwarg.annotation)
            self._in_annotation = False
        for dec in node.decorator_list:
            self.visit(dec)
        for stmt in node.body:
            self.visit(stmt)

    def visit_Name(self, node: ast.Name) -> None:
        if node.id == self.target_symbol:
            self.total_references += 1
            if self._in_annotation:
                self.annotation_references += 1
            else:
                self.runtime_references += 1

    def visit_Attribute(self, node: ast.Attribute) -> None:
        # If accessing module.attr
        if isinstance(node.value, ast.Name) and node.value.id == self.target_symbol:
            self.total_references += 1
            if self._in_annotation:
                self.annotation_references += 1
            else:
                self.runtime_references += 1
        self.generic_visit(node)


def analyze_symbol_usage(tree: ast.AST, symbol: str) -> SymbolUsageVisitor:
    """Analyze references of a symbol within an AST."""
    visitor = SymbolUsageVisitor(symbol)
    for node in tree.body:
        # Skip import statements themselves
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        visitor.visit(node)
    return visitor


def extract_imported_symbol(node: ast.AST, target_line: int, target_module: Optional[str] = None) -> Optional[str]:
    """Identify the specific imported symbol or alias at the target line."""
    if isinstance(node, ast.Import):
        for alias in node.names:
            if target_module and (alias.name == target_module or alias.name.endswith("." + target_module)):
                return alias.asname or alias.name.split(".")[0]
        if node.names:
            return node.names[0].asname or node.names[0].name.split(".")[0]
    elif isinstance(node, ast.ImportFrom):
        if len(node.names) == 1:
            return node.names[0].asname or node.names[0].name
        for alias in node.names:
            # Check symbol
            return alias.asname or alias.name
    return None
