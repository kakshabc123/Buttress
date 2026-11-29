"""Remediation rule to defer top-level imports into local function scopes to resolve circular cycles."""

from __future__ import annotations

import ast
import hashlib
from typing import Any, Optional

from buttress.domain.finding import Finding
from buttress.remediation.diff import DiffGenerator
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationProposal,
    SafetyClassification,
)
from buttress.remediation.rules.ast_utils import extract_imported_symbol
from buttress.remediation.rules.base import BaseRemediationRule
from buttress.remediation.transformer import SourceCodeTransformer


class FunctionUsageFinder(ast.NodeVisitor):
    """Finds all top-level functions or methods where a symbol is referenced."""

    def __init__(self, target_symbol: str) -> None:
        self.target_symbol = target_symbol
        self.current_function: Optional[ast.FunctionDef | ast.AsyncFunctionDef] = None
        self.functions_using_symbol: set[ast.FunctionDef | ast.AsyncFunctionDef] = set()
        self.used_outside_functions = False

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        # Decorators, default arguments, and annotations execute at definition time (module import time)
        for dec in node.decorator_list:
            self.visit(dec)
        for default in node.args.defaults + [d for d in node.args.kw_defaults if d]:
            self.visit(default)
        if node.returns:
            self.visit(node.returns)
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            if arg.annotation:
                self.visit(arg.annotation)

        prev = self.current_function
        self.current_function = node
        for stmt in node.body:
            self.visit(stmt)
        self.current_function = prev

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        for dec in node.decorator_list:
            self.visit(dec)
        for default in node.args.defaults + [d for d in node.args.kw_defaults if d]:
            self.visit(default)
        if node.returns:
            self.visit(node.returns)
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            if arg.annotation:
                self.visit(arg.annotation)

        prev = self.current_function
        self.current_function = node
        for stmt in node.body:
            self.visit(stmt)
        self.current_function = prev

    def visit_Name(self, node: ast.Name) -> None:
        if node.id == self.target_symbol:
            if self.current_function:
                self.functions_using_symbol.add(self.current_function)
            else:
                self.used_outside_functions = True

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if isinstance(node.value, ast.Name) and node.value.id == self.target_symbol:
            if self.current_function:
                self.functions_using_symbol.add(self.current_function)
            else:
                self.used_outside_functions = True
        self.generic_visit(node)


class LazyImportWrapperRule(BaseRemediationRule):
    """Defers top-level import statements into function scopes to resolve circular dependencies."""

    rule_id = "lazy_import_wrapper"
    name = "Convert to Lazy Function Import"
    description = "Moves top-level import inside calling functions to break import-time circular dependency cycles."
    supported_contract_types = ("acyclic_siblings", "forbidden", "custom")
    supported_capabilities = ("forbidden_dependencies", "allowed_dependencies", "restricted_imports", "module_ownership")
    safety = SafetyClassification.POTENTIAL_SIDE_EFFECTS

    @staticmethod
    def _is_top_level_import(tree: ast.Module, import_node: ast.stmt) -> bool:
        """Return True only when import_node sits directly in module top-level body."""
        return import_node in tree.body

    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        full_path, source = self._get_file_and_source(finding, context)
        if not full_path or not source or not finding.location:
            return False

        try:
            tree = ast.parse(source)
        except SyntaxError:
            return False

        node = SourceCodeTransformer.find_import_node_at_line(tree, finding.location.line)
        if not node or not self._is_top_level_import(tree, node):
            return False

        target_sym = extract_imported_symbol(
            node, finding.location.line, target_module=finding.target_module, message=finding.message
        )
        if not target_sym:
            return False

        finder = FunctionUsageFinder(target_sym)
        for n in tree.body:
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                continue
            finder.visit(n)

        # Can automatically fix if used ONLY inside exactly one function and not at module level
        return not finder.used_outside_functions and len(finder.functions_using_symbol) == 1

    def evaluate(self, finding: Finding, context: Any = None) -> RemediationProposal:
        full_path, source = self._get_file_and_source(finding, context)
        if not full_path or not source or not finding.location:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation="Source location for finding is missing or inaccessible.",
                blocked_reason="Source file not found on disk.",
            )

        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation=f"Source file contains syntax errors: {exc.msg}",
                blocked_reason=f"Python syntax error on line {exc.lineno}",
            )

        node = SourceCodeTransformer.find_import_node_at_line(tree, finding.location.line)
        if not node:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation=f"No import statement found at line {finding.location.line}.",
                blocked_reason="AST node missing at coordinates.",
            )
        if not self._is_top_level_import(tree, node):
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.MANUAL,
                explanation="Import is already deferred inside a local scope; lazy wrapping cannot resolve this boundary.",
            )

        target_sym = extract_imported_symbol(
            node, finding.location.line, target_module=finding.target_module, message=finding.message
        )
        if not target_sym:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.MANUAL,
                explanation="Cannot determine imported symbol to defer.",
            )

        finder = FunctionUsageFinder(target_sym)
        for n in tree.body:
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                continue
            finder.visit(n)

        if finder.used_outside_functions:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.MANUAL,
                explanation=(
                    f"Symbol '{target_sym}' is referenced at module-level scope. "
                    "Cannot be lazily deferred into a function without causing NameError at import time."
                ),
            )

        if len(finder.functions_using_symbol) != 1:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.MANUAL,
                explanation=(
                    f"Symbol '{target_sym}' is used across {len(finder.functions_using_symbol)} functions. "
                    "Deferring to individual functions requires manual architectural extraction."
                ),
            )

        target_func_node = next(iter(finder.functions_using_symbol))
        target_func_name = target_func_node.name

        # Build lazy transformation
        lines = source.replace("\r\n", "\n").split("\n")
        first_stmt = target_func_node.body[0] if target_func_node.body else None
        if first_stmt and first_stmt.lineno == target_func_node.lineno:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.MANUAL,
                explanation=f"Function '{target_func_name}' uses a single-line body; convert it to a multi-line block before wrapping imports lazily.",
            )
        rel_path = finding.location.file_path
        end_line = getattr(node, "end_lineno", node.lineno)
        raw_import_stmt = "\n".join(lines[node.lineno - 1:end_line])

        # Determine function indentation
        func_first_line = lines[target_func_node.lineno - 1]
        base_indent = len(func_first_line) - len(func_first_line.lstrip())
        inner_indent = " " * (base_indent + 4)

        edits: list[FileEdit] = []

        # Check multi-symbol import splitting
        if isinstance(node, ast.ImportFrom) and len(node.names) > 1:
            matching_alias = next((a for a in node.names if a.name == target_sym or a.asname == target_sym), None)
            if matching_alias:
                remaining_names = [
                    (f"{a.name} as {a.asname}" if a.asname else a.name)
                    for a in node.names
                    if a != matching_alias
                ]
                indent = lines[node.lineno - 1][:node.col_offset]
                mod_str = ("." * (node.level or 0)) + (node.module or "")
                new_top_stmt = f"{indent}from {mod_str} import {', '.join(remaining_names)}"

                edits.append(
                    FileEdit(
                        file_path=rel_path,
                        start_line=node.lineno,
                        start_col=0,
                        end_line=end_line,
                        end_col=len(lines[end_line - 1]),
                        replacement=new_top_stmt,
                        original_text=raw_import_stmt,
                    )
                )

                sym_part = f"{matching_alias.name} as {matching_alias.asname}" if matching_alias.asname else matching_alias.name
                func_import_stmt = f"from {mod_str} import {sym_part}"
                indented_stmt = f"{inner_indent}{func_import_stmt}\n"
            else:
                edits.append(
                    FileEdit(
                        file_path=rel_path,
                        start_line=node.lineno,
                        start_col=0,
                        end_line=end_line + 1 if end_line < len(lines) else end_line,
                        end_col=0 if end_line < len(lines) else len(lines[end_line - 1]),
                        replacement="",
                        original_text=raw_import_stmt,
                    )
                )
                indented_stmt = f"{inner_indent}{raw_import_stmt.strip()}\n"
        elif isinstance(node, ast.Import) and len(node.names) > 1:
            matching_alias = next((a for a in node.names if a.name == target_sym or a.asname == target_sym), None)
            if matching_alias:
                remaining_names = [
                    (f"{a.name} as {a.asname}" if a.asname else a.name)
                    for a in node.names
                    if a != matching_alias
                ]
                indent = lines[node.lineno - 1][:node.col_offset]
                new_top_stmt = f"{indent}import {', '.join(remaining_names)}"

                edits.append(
                    FileEdit(
                        file_path=rel_path,
                        start_line=node.lineno,
                        start_col=0,
                        end_line=end_line,
                        end_col=len(lines[end_line - 1]),
                        replacement=new_top_stmt,
                        original_text=raw_import_stmt,
                    )
                )

                sym_part = f"{matching_alias.name} as {matching_alias.asname}" if matching_alias.asname else matching_alias.name
                func_import_stmt = f"import {sym_part}"
                indented_stmt = f"{inner_indent}{func_import_stmt}\n"
            else:
                edits.append(
                    FileEdit(
                        file_path=rel_path,
                        start_line=node.lineno,
                        start_col=0,
                        end_line=end_line + 1 if end_line < len(lines) else end_line,
                        end_col=0 if end_line < len(lines) else len(lines[end_line - 1]),
                        replacement="",
                        original_text=raw_import_stmt,
                    )
                )
                indented_stmt = f"{inner_indent}{raw_import_stmt.strip()}\n"
        else:
            edits.append(
                FileEdit(
                    file_path=rel_path,
                    start_line=node.lineno,
                    start_col=0,
                    end_line=end_line + 1 if end_line < len(lines) else end_line,
                    end_col=0 if end_line < len(lines) else len(lines[end_line - 1]),
                    replacement="",
                    original_text=raw_import_stmt,
                )
            )
            indented_stmt = f"{inner_indent}{raw_import_stmt.strip()}\n"

        # Insert as first statement in function body (or after docstring if docstring exists)
        insert_line = target_func_node.lineno
        first_stmt = target_func_node.body[0] if target_func_node.body else None
        if first_stmt and isinstance(first_stmt, ast.Expr) and isinstance(first_stmt.value, ast.Constant) and isinstance(first_stmt.value.value, str):
            # Has docstring
            insert_line = getattr(first_stmt, "end_lineno", first_stmt.lineno)

        edits.append(
            FileEdit(
                file_path=rel_path,
                start_line=insert_line,
                start_col=len(lines[insert_line - 1]),
                end_line=insert_line,
                end_col=len(lines[insert_line - 1]),
                replacement="\n" + indented_stmt.rstrip("\n"),
                original_text="",
            )
        )

        mod_content = SourceCodeTransformer.apply_edits(source, edits)
        diff = DiffGenerator.compute_diff(
            file_path=rel_path.as_posix(),
            original_content=source,
            modified_content=mod_content,
        )
        source_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()

        return RemediationProposal(
            proposal_id=f"prop_{finding.id}_{self.rule_id}",
            finding_id=finding.id,
            rule_id=self.rule_id,
            rule_name=self.name,
            fixability=FixabilityStatus.AUTOMATIC,
            explanation=f"Moved top-level import '{target_sym}' lazily into '{target_func_name}()' to eliminate circular cycle.",
            safety=self.safety,
            potential_side_effects=("Import timing changes from module import to first function execution.",),
            file_path=rel_path.as_posix(),
            source_hash_before=source_hash,
            edits=tuple(edits),
            diff=diff,
        )
