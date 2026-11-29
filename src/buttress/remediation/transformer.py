"""AST and Token-aware surgical source code transformation engine.

Preserves exact formatting, indentation, docstrings, comments, line endings,
and encoding declarations. Never uses naive regular expression replacements.
"""

from __future__ import annotations

import ast
import importlib.util
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Sequence

from buttress.domain.exceptions import SourceAnalysisError
from buttress.remediation.conflicts import ConflictDetector
from buttress.remediation.models import FileEdit, FixabilityStatus, SafetyClassification


class SourceTransformationError(SourceAnalysisError):
    """Raised when an AST source transformation cannot be safely applied or results in invalid syntax."""

    def __init__(self, message: str, file_path: Optional[str] = None, line: Optional[int] = None) -> None:
        super().__init__(message=message, error_code="TRANSFORMATION_FAILED", resource=file_path)
        self.file_path = file_path
        self.line = line


@dataclass(frozen=True)
class ImportTransformationResult:
    """Outcome of a semantic import transformation with safety and binding analysis."""

    modified_source: str
    edits: list[FileEdit]
    safety: SafetyClassification
    fixability: FixabilityStatus
    bound_name_changed: bool
    references_rewritten: int
    explanation: str
    blocked_reason: Optional[str] = None
    warnings: list[str] = field(default_factory=list)


class SemanticImportTransformer:
    """Semantically-sound, AST-driven import transformation and safety verification engine."""

    @staticmethod
    def find_attribute_chains(
        tree: ast.AST,
        target_module: str,
        ignore_lines: Optional[set[int]] = None,
    ) -> list[tuple[int, int, int, int]]:
        """Locate all AST references to target_module (e.g. 'app.legacy.crypto').

        Returns list of (start_line, start_col, end_line, end_col).
        """
        parts = target_module.split(".")
        matches: list[tuple[int, int, int, int]] = []
        ignored = ignore_lines or set()

        for node in ast.walk(tree):
            if getattr(node, "lineno", None) in ignored:
                continue

            # Case A: Multi-part attribute chain (e.g. app.legacy.crypto)
            if len(parts) > 1 and isinstance(node, ast.Attribute):
                curr: ast.AST = node
                node_parts = []
                while isinstance(curr, ast.Attribute):
                    node_parts.append(curr.attr)
                    curr = curr.value
                if isinstance(curr, ast.Name):
                    node_parts.append(curr.id)
                    chain = list(reversed(node_parts))
                    if chain == parts:
                        end_l = getattr(node, "end_lineno", node.lineno)
                        end_c = getattr(node, "end_col_offset", node.col_offset + len(target_module))
                        matches.append((node.lineno, node.col_offset, end_l, end_c))

            # Case B: Single identifier (e.g. crypto)
            elif len(parts) == 1 and isinstance(node, ast.Name) and node.id == target_module:
                if not isinstance(getattr(node, "ctx", None), ast.Store):
                    end_l = getattr(node, "end_lineno", node.lineno)
                    end_c = getattr(node, "end_col_offset", node.col_offset + len(target_module))
                    matches.append((node.lineno, node.col_offset, end_l, end_c))

        return matches

    @staticmethod
    def detect_dynamic_constructs(tree: ast.AST) -> tuple[bool, bool, list[str]]:
        """Detect wildcard imports, getattr, globals(), locals(), or dynamic reflection."""
        has_wildcard = False
        has_dynamic = False
        warnings: list[str] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if any(alias.name == "*" for alias in node.names):
                    has_wildcard = True
                    warnings.append("Module contains wildcard imports ('*'), making symbol resolution ambiguous.")
            elif isinstance(node, ast.Call):
                func_name = ""
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr
                if func_name in ("getattr", "setattr", "eval", "exec", "globals", "locals", "__import__", "import_module"):
                    has_dynamic = True
                    warnings.append(f"Module contains dynamic reflection construct: '{func_name}'.")

        return has_wildcard, has_dynamic, warnings

    @staticmethod
    def verify_replacement(
        project_root: Optional[Path],
        new_module: str,
        symbol: Optional[str] = None,
        relative_to: Optional[Path] = None,
        strict_exists: bool = False,
    ) -> tuple[bool, Optional[str]]:
        """Statically verify whether the replacement module and symbol exist."""
        if not project_root:
            return True, None

        norm_root = Path(project_root).resolve()

        # 1. Relative import resolution
        found_path: Optional[Path] = None
        if new_module.startswith("."):
            if not relative_to:
                return True, None
            dots = len(new_module) - len(new_module.lstrip("."))
            sub_mod = new_module.lstrip(".")
            base_dir = Path(relative_to)
            for _ in range(dots - 1):
                base_dir = base_dir.parent
            file_cand = base_dir / (sub_mod.replace(".", "/") + ".py")
            init_cand = base_dir / sub_mod.replace(".", "/") / "__init__.py"
            found_path = file_cand if file_cand.is_file() else (init_cand if init_cand.is_file() else None)
        else:
            # 2. Absolute import resolution in project
            mod_path = new_module.replace(".", "/")
            candidates = [
                norm_root / (mod_path + ".py"),
                norm_root / mod_path / "__init__.py",
                norm_root / "src" / (mod_path + ".py"),
                norm_root / "src" / mod_path / "__init__.py",
            ]
            found_path = next((c for c in candidates if c.is_file()), None)

        if found_path:
            # Module exists on disk. If symbol requested, inspect its AST
            if symbol:
                try:
                    target_tree = ast.parse(found_path.read_text(encoding="utf-8"))
                    defined_symbols: set[str] = set()
                    for b_node in target_tree.body:
                        if isinstance(b_node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                            defined_symbols.add(b_node.name)
                        elif isinstance(b_node, ast.Assign):
                            for t in b_node.targets:
                                if isinstance(t, ast.Name):
                                    defined_symbols.add(t.id)
                                    if t.id == "__all__" and isinstance(b_node.value, (ast.List, ast.Tuple)):
                                        for elt in b_node.value.elts:
                                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                                defined_symbols.add(elt.value)
                        elif isinstance(b_node, (ast.Import, ast.ImportFrom)):
                            for a in b_node.names:
                                defined_symbols.add(a.asname or a.name)

                    if symbol not in defined_symbols:
                        return False, f"Symbol '{symbol}' not found in replacement module '{new_module}' at {found_path.as_posix()}."
                except Exception:
                    pass
            return True, None

        # 3. Standard library or environment installed package check
        try:
            first_pkg = new_module.lstrip(".").split(".")[0]
            if first_pkg:
                spec = importlib.util.find_spec(first_pkg)
                if spec is not None:
                    return True, None
        except Exception:
            pass

        if strict_exists:
            return False, f"Replacement module '{new_module}' does not exist on disk or in the Python runtime."
        return True, None

    @classmethod
    def transform(
        cls,
        file_path: Path | str,
        source: str,
        target_line: Optional[int],
        old_module: str,
        new_module: str,
        symbol: Optional[str] = None,
        new_symbol: Optional[str] = None,
        project_root: Optional[Path] = None,
        rewrite_references: bool = True,
        strict_match: bool = True,
        strict_verify: bool = False,
        comment: Optional[str] = None,
    ) -> ImportTransformationResult:
        """Execute semantically-sound AST import replacement and reference rewriting."""
        if target_line is None or target_line < 1:
            return ImportTransformationResult(
                modified_source=source,
                edits=[],
                safety=SafetyClassification.REQUIRES_ATTENTION,
                fixability=FixabilityStatus.BLOCKED,
                bound_name_changed=False,
                references_rewritten=0,
                explanation="Finding location line is missing or invalid.",
                blocked_reason="Missing line number.",
            )

        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            return ImportTransformationResult(
                modified_source=source,
                edits=[],
                safety=SafetyClassification.REQUIRES_ATTENTION,
                fixability=FixabilityStatus.BLOCKED,
                bound_name_changed=False,
                references_rewritten=0,
                explanation=f"Source file contains syntax errors: {exc.msg}",
                blocked_reason=f"SyntaxError at line {exc.lineno}",
            )

        node = SourceCodeTransformer.find_import_node_at_line(tree, target_line)
        if not node:
            return ImportTransformationResult(
                modified_source=source,
                edits=[],
                safety=SafetyClassification.REQUIRES_ATTENTION,
                fixability=FixabilityStatus.BLOCKED,
                bound_name_changed=False,
                references_rewritten=0,
                explanation=f"No import statement found at line {target_line}.",
                blocked_reason=f"Line {target_line} is not an import statement.",
            )

        lines = source.replace("\r\n", "\n").split("\n")
        start_line = node.lineno
        end_line = getattr(node, "end_lineno", node.lineno)

        if start_line > len(lines) or end_line > len(lines):
            return ImportTransformationResult(
                modified_source=source,
                edits=[],
                safety=SafetyClassification.REQUIRES_ATTENTION,
                fixability=FixabilityStatus.BLOCKED,
                bound_name_changed=False,
                references_rewritten=0,
                explanation="Target line index outside file range.",
                blocked_reason="Line number out of bounds.",
            )

        # Match validation
        matching_alias: Optional[ast.alias] = None
        is_matching = False

        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == old_module or alias.name.startswith(old_module + "."):
                    matching_alias = alias
                    is_matching = True
                    break
                elif symbol and (alias.asname == symbol or alias.name == symbol):
                    matching_alias = alias
                    is_matching = True
                    break
                elif old_module in alias.name.split("."):
                    matching_alias = alias
                    is_matching = True
                    break

        elif isinstance(node, ast.ImportFrom):
            node_mod = ("." * (node.level or 0)) + (node.module or "")
            if (
                node_mod == old_module
                or node_mod.startswith(old_module + ".")
                or (node.module and old_module in node.module.split("."))
            ):
                is_matching = True
                if symbol:
                    matching_alias = next((a for a in node.names if a.name == symbol or a.asname == symbol), None)
                else:
                    matching_alias = node.names[0] if len(node.names) == 1 else None
            else:
                leaf = old_module.split(".")[-1]
                target_sym = symbol or leaf
                matching_alias = next((a for a in node.names if a.name == target_sym or a.asname == target_sym), None)
                if matching_alias:
                    is_matching = True

        if not is_matching:
            if strict_match:
                return ImportTransformationResult(
                    modified_source=source,
                    edits=[],
                    safety=SafetyClassification.REQUIRES_ATTENTION,
                    fixability=FixabilityStatus.BLOCKED,
                    bound_name_changed=False,
                    references_rewritten=0,
                    explanation=f"Import statement at line {target_line} does not match target module '{old_module}'.",
                    blocked_reason=f"Mismatched import at line {target_line}.",
                )
            else:
                return ImportTransformationResult(
                    modified_source=source,
                    edits=[],
                    safety=SafetyClassification.SAFE,
                    fixability=FixabilityStatus.MANUAL,
                    bound_name_changed=False,
                    references_rewritten=0,
                    explanation="No matching target module on specified line.",
                )

        has_wildcard, has_dynamic, dyn_warnings = cls.detect_dynamic_constructs(tree)

        # Static target verification
        valid_target, verify_err = cls.verify_replacement(
            project_root=project_root,
            new_module=new_module,
            symbol=new_symbol or symbol,
            relative_to=Path(file_path).parent if project_root and file_path else None,
            strict_exists=strict_verify,
        )
        if not valid_target:
            return ImportTransformationResult(
                modified_source=source,
                edits=[],
                safety=SafetyClassification.REQUIRES_ATTENTION,
                fixability=FixabilityStatus.BLOCKED,
                bound_name_changed=False,
                references_rewritten=0,
                explanation=f"Cannot safely remediate: {verify_err}",
                blocked_reason=verify_err,
            )

        orig_stmt = "\n".join(lines[start_line - 1:end_line])
        indent = lines[start_line - 1][:node.col_offset]

        # Extract trailing comment if any
        trailing_comment = ""
        last_line_text = lines[end_line - 1]
        c_match = re.search(r"\s*(#.*)$", last_line_text)
        if c_match:
            trailing_comment = "  " + c_match.group(1).strip()

        bound_name_changed = False
        references_rewritten = 0
        ref_edits: list[FileEdit] = []

        if isinstance(node, ast.ImportFrom):
            node_mod = ("." * (node.level or 0)) + (node.module or "")
            eff_new_module = (
                new_module + node_mod[len(old_module):]
                if node_mod.startswith(old_module + ".") and not new_module.endswith(node_mod[len(old_module):])
                else new_module
            )
            # Subcase 1: multi-symbol ImportFrom where only one symbol is restricted
            if len(node.names) > 1 and matching_alias is not None:
                remaining_aliases = [a for a in node.names if a != matching_alias]
                retained_parts = [f"{a.name} as {a.asname}" if a.asname else a.name for a in remaining_aliases]
                stmt_retained = f"{indent}from {node_mod} import {', '.join(retained_parts)}{trailing_comment}"

                sym_out = new_symbol or (symbol if symbol else matching_alias.name)
                as_out = f" as {matching_alias.asname}" if matching_alias.asname else ""
                stmt_redirected = f"{indent}from {eff_new_module} import {sym_out}{as_out}"

                new_stmt = f"{stmt_retained}\n{stmt_redirected}"
                bound_name_changed = False
            else:
                # Subcase 2: Single symbol or all symbols in ImportFrom
                sym_parts = []
                for a in node.names:
                    s_name = new_symbol if (new_symbol and a == matching_alias) else a.name
                    as_name = f" as {a.asname}" if a.asname else ""
                    sym_parts.append(f"{s_name}{as_name}")
                new_stmt = f"{indent}from {eff_new_module} import {', '.join(sym_parts)}{trailing_comment}"
                bound_name_changed = False

        elif isinstance(node, ast.Import):
            # Check if multiple modules imported in one statement: import a, b
            if len(node.names) > 1 and matching_alias is not None:
                eff_new_module = (
                    new_module + matching_alias.name[len(old_module):]
                    if matching_alias.name.startswith(old_module + ".") and not new_module.endswith(matching_alias.name[len(old_module):])
                    else new_module
                )
                remaining_aliases = [a for a in node.names if a != matching_alias]
                retained_parts = [f"{a.name} as {a.asname}" if a.asname else a.name for a in remaining_aliases]
                stmt_retained = f"{indent}import {', '.join(retained_parts)}{trailing_comment}"

                if symbol:
                    target_as = matching_alias.asname or matching_alias.name.split(".")[-1]
                    stmt_redirected = f"{indent}from {eff_new_module} import {symbol} as {target_as}"
                    bound_name_changed = False
                elif matching_alias.asname:
                    stmt_redirected = f"{indent}import {eff_new_module} as {matching_alias.asname}"
                    bound_name_changed = False
                else:
                    stmt_redirected = f"{indent}import {eff_new_module}"
                    bound_name_changed = True
                matched_old_name = matching_alias.name
                new_stmt = f"{stmt_retained}\n{stmt_redirected}"
            else:
                alias = matching_alias or node.names[0]
                eff_new_module = (
                    new_module + alias.name[len(old_module):]
                    if alias.name.startswith(old_module + ".") and not new_module.endswith(alias.name[len(old_module):])
                    else new_module
                )
                matched_old_name = alias.name
                if symbol:
                    target_as = alias.asname or alias.name.split(".")[-1]
                    new_stmt = f"{indent}from {eff_new_module} import {symbol} as {target_as}{trailing_comment}"
                    bound_name_changed = False
                elif alias.asname:
                    # Aliased import: import old as alias -> import new as alias
                    new_stmt = f"{indent}import {eff_new_module} as {alias.asname}{trailing_comment}"
                    bound_name_changed = False
                else:
                    # Unaliased import: import old -> import new
                    new_stmt = f"{indent}import {eff_new_module}{trailing_comment}"
                    bound_name_changed = True

            # If unaliased import changed the bound name, rewrite downstream references in AST
            if bound_name_changed and rewrite_references:
                ref_spans = cls.find_attribute_chains(
                    tree,
                    matched_old_name,
                    ignore_lines=set(range(start_line, end_line + 1)),
                )
                for r_line_s, r_col_s, r_line_e, r_col_e in ref_spans:
                    ref_edits.append(
                        FileEdit(
                            file_path=Path(file_path),
                            start_line=r_line_s,
                            start_col=r_col_s,
                            end_line=r_line_e,
                            end_col=r_col_e,
                            replacement=eff_new_module,
                            original_text=matched_old_name,
                        )
                    )
                references_rewritten = len(ref_edits)

        # Safety classification
        if has_wildcard or has_dynamic:
            safety = SafetyClassification.REQUIRES_ATTENTION
        elif bound_name_changed:
            safety = SafetyClassification.POTENTIAL_BEHAVIORAL_CHANGE
        else:
            safety = SafetyClassification.SAFE

        if comment:
            new_stmt = f"{indent}{comment}\n{new_stmt}"

        # Construct surgical edits
        import_edit = FileEdit(
            file_path=Path(file_path),
            start_line=start_line,
            start_col=0,
            end_line=end_line,
            end_col=len(lines[end_line - 1]),
            replacement=new_stmt,
            original_text=orig_stmt,
        )

        all_edits = [import_edit] + ref_edits

        try:
            modified_source = SourceCodeTransformer.apply_edits(source, all_edits)
        except Exception as exc:
            return ImportTransformationResult(
                modified_source=source,
                edits=[],
                safety=SafetyClassification.REQUIRES_ATTENTION,
                fixability=FixabilityStatus.BLOCKED,
                bound_name_changed=bound_name_changed,
                references_rewritten=references_rewritten,
                explanation=f"Transformation failed during edit application: {exc}",
                blocked_reason=str(exc),
            )

        explanation = f"Rewrote import of '{old_module}' to '{new_module}'."
        if references_rewritten > 0:
            explanation += f" Updated {references_rewritten} downstream reference(s)."
        elif bound_name_changed:
            explanation += " (0 downstream references found; potential module import side-effects)."

        return ImportTransformationResult(
            modified_source=modified_source,
            edits=all_edits,
            safety=safety,
            fixability=FixabilityStatus.AUTOMATIC,
            bound_name_changed=bound_name_changed,
            references_rewritten=references_rewritten,
            explanation=explanation,
            warnings=dyn_warnings,
        )


class SourceCodeTransformer:
    """Surgically edits Python source code using AST node coordinates."""

    @staticmethod
    def detect_line_ending(content: str) -> str:
        """Detect whether source uses Windows CRLF or POSIX LF line endings."""
        return "\r\n" if "\r\n" in content else "\n"

    @staticmethod
    def apply_edits(source: str, edits: Sequence[FileEdit]) -> str:
        """Apply a sequence of non-conflicting FileEdits in reverse order to preserve offsets."""
        if not edits:
            return source

        line_ending = SourceCodeTransformer.detect_line_ending(source)
        # Normalize to LF for manipulation, convert back at the end
        normalized = source.replace("\r\n", "\n")
        lines = normalized.split("\n")

        ordered_edits = ConflictDetector.order_file_edits(edits)

        for edit in ordered_edits:
            # 1-indexed to 0-indexed
            s_line = edit.start_line - 1
            e_line = edit.end_line - 1

            if s_line < 0 or s_line >= len(lines):
                raise SourceTransformationError(
                    f"Start line {edit.start_line} out of range (total lines: {len(lines)})",
                    file_path=str(edit.file_path),
                    line=edit.start_line,
                )
            if e_line < 0 or e_line >= len(lines):
                raise SourceTransformationError(
                    f"End line {edit.end_line} out of range (total lines: {len(lines)})",
                    file_path=str(edit.file_path),
                    line=edit.end_line,
                )

            # Extract line prefixes and suffixes
            before = lines[s_line][:edit.start_col]
            after = lines[e_line][edit.end_col:]

            replacement_text = edit.replacement.replace("\r\n", "\n")
            replacement_lines = replacement_text.split("\n")

            if len(replacement_lines) == 1:
                # Single line replacement
                new_line = before + replacement_lines[0] + after
                lines[s_line:e_line + 1] = [new_line]
            else:
                # Multi-line replacement
                first = before + replacement_lines[0]
                last = replacement_lines[-1] + after
                middle = replacement_lines[1:-1]
                lines[s_line:e_line + 1] = [first] + middle + [last]

        result = "\n".join(lines)

        if line_ending == "\r\n":
            result = result.replace("\n", "\r\n")

        # Syntax verification: Validate that the resulting source parses as valid Python AST
        try:
            ast.parse(result)
        except SyntaxError as exc:
            raise SourceTransformationError(
                f"Transformation produced invalid Python syntax: {exc.msg} at line {exc.lineno}",
                file_path=str(edits[0].file_path) if edits else None,
                line=exc.lineno,
            ) from exc

        return result

    @staticmethod
    def find_import_node_at_line(tree: ast.AST, target_line: int) -> Optional[ast.Import | ast.ImportFrom]:
        """Find the Import or ImportFrom AST node covering the specified line."""
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                end_lineno = getattr(node, "end_lineno", node.lineno)
                if node.lineno <= target_line <= end_lineno:
                    return node
        return None

    @staticmethod
    def remove_import(
        file_path: Path,
        source: str,
        target_line: int,
        symbol: Optional[str] = None,
    ) -> tuple[str, list[FileEdit]]:
        """Remove an import statement or a specific imported symbol from an import statement."""
        tree = ast.parse(source)
        node = SourceCodeTransformer.find_import_node_at_line(tree, target_line)
        if not node:
            raise SourceTransformationError(
                f"No import statement found at line {target_line}",
                file_path=str(file_path),
                line=target_line,
            )

        end_line = getattr(node, "end_lineno", node.lineno)
        lines = source.replace("\r\n", "\n").split("\n")

        # Case 1: ImportFrom with multiple symbols, removing only one symbol
        if symbol and isinstance(node, ast.ImportFrom) and len(node.names) > 1:
            matching_alias = next((a for a in node.names if a.name == symbol or a.asname == symbol), None)
            if matching_alias:
                # Remove just this symbol from the import line
                remaining_names = [
                    (f"{a.name} as {a.asname}" if a.asname else a.name)
                    for a in node.names
                    if a != matching_alias
                ]
                indent = lines[node.lineno - 1][:node.col_offset]
                mod_str = ("." * (node.level or 0)) + (node.module or "")
                new_stmt = f"{indent}from {mod_str} import {', '.join(remaining_names)}"

                edit = FileEdit(
                    file_path=file_path,
                    start_line=node.lineno,
                    start_col=0,
                    end_line=end_line,
                    end_col=len(lines[end_line - 1]),
                    replacement=new_stmt,
                    original_text="\n".join(lines[node.lineno - 1:end_line]),
                )
                modified = SourceCodeTransformer.apply_edits(source, [edit])
                return modified, [edit]

        # Case 2: Entire import statement removal
        # Check if entire lines can be cleanly removed
        start_line = node.lineno
        # If the line after is empty and the line before is empty, clean removal
        orig_text = "\n".join(lines[start_line - 1:end_line])

        # If the line contains other statements (separated by semicolon), handle column offsets
        raw_first_line = lines[start_line - 1]
        if ";" in raw_first_line:
            edit = FileEdit(
                file_path=file_path,
                start_line=start_line,
                start_col=node.col_offset,
                end_line=end_line,
                end_col=getattr(node, "end_col_offset", len(lines[end_line - 1])),
                replacement="",
                original_text=orig_text,
            )
        else:
            # Delete full line(s)
            # If the next line exists and is empty and previous line is empty, avoid double blank line
            end_col = len(lines[end_line - 1])
            # If there's a trailing newline, consume it by replacing with empty string
            edit = FileEdit(
                file_path=file_path,
                start_line=start_line,
                start_col=0,
                end_line=end_line + 1 if end_line < len(lines) else end_line,
                end_col=0 if end_line < len(lines) else end_col,
                replacement="",
                original_text=orig_text,
            )

        modified = SourceCodeTransformer.apply_edits(source, [edit])
        return modified, [edit]

    @staticmethod
    def wrap_in_type_checking(
        file_path: Path,
        source: str,
        target_line: int,
        symbol: Optional[str] = None,
    ) -> tuple[str, list[FileEdit]]:
        """Wrap an import statement into an `if TYPE_CHECKING:` guard block."""
        tree = ast.parse(source)
        node = SourceCodeTransformer.find_import_node_at_line(tree, target_line)
        if not node:
            raise SourceTransformationError(
                f"No import statement found at line {target_line}",
                file_path=str(file_path),
                line=target_line,
            )

        lines = source.replace("\r\n", "\n").split("\n")
        end_line = getattr(node, "end_lineno", node.lineno)
        import_stmt_lines = lines[node.lineno - 1:end_line]

        # Check if TYPE_CHECKING and `from __future__ import annotations` are already imported in tree
        has_type_checking_import = False
        has_future_annotations = False
        existing_type_checking_if: Optional[ast.If] = None

        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module == "__future__":
                if any(alias.name == "annotations" for alias in n.names):
                    has_future_annotations = True
            elif isinstance(n, ast.ImportFrom) and n.module == "typing":
                if any(alias.name == "TYPE_CHECKING" for alias in n.names):
                    has_type_checking_import = True
            elif isinstance(n, ast.If):
                is_tc = (
                    (isinstance(n.test, ast.Name) and n.test.id == "TYPE_CHECKING")
                    or (isinstance(n.test, ast.Attribute) and n.test.attr == "TYPE_CHECKING")
                )
                if is_tc:
                    existing_type_checking_if = n

        edits: list[FileEdit] = []

        # 1. Remove the original import (or specific symbol from multi-symbol import)
        if symbol and isinstance(node, ast.ImportFrom) and len(node.names) > 1:
            matching_alias = next((a for a in node.names if a.name == symbol or a.asname == symbol), None)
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
                        file_path=file_path,
                        start_line=node.lineno,
                        start_col=0,
                        end_line=end_line,
                        end_col=len(lines[end_line - 1]),
                        replacement=new_top_stmt,
                        original_text="\n".join(lines[node.lineno - 1:end_line]),
                    )
                )

                sym_part = f"{matching_alias.name} as {matching_alias.asname}" if matching_alias.asname else matching_alias.name
                import_stmt_lines = [f"from {mod_str} import {sym_part}"]
            else:
                orig_text = "\n".join(import_stmt_lines)
                edits.append(
                    FileEdit(
                        file_path=file_path,
                        start_line=node.lineno,
                        start_col=0,
                        end_line=end_line + 1 if end_line < len(lines) else end_line,
                        end_col=0 if end_line < len(lines) else len(lines[end_line - 1]),
                        replacement="",
                        original_text=orig_text,
                    )
                )
        else:
            orig_text = "\n".join(import_stmt_lines)
            edits.append(
                FileEdit(
                    file_path=file_path,
                    start_line=node.lineno,
                    start_col=0,
                    end_line=end_line + 1 if end_line < len(lines) else end_line,
                    end_col=0 if end_line < len(lines) else len(lines[end_line - 1]),
                    replacement="",
                    original_text=orig_text,
                )
            )

        # 2. Insert inside existing TYPE_CHECKING block or create a new block
        indented_import = "\n".join("    " + line.strip() for line in import_stmt_lines)

        if existing_type_checking_if:
            # Append indented import to the end of the existing IF block body
            last_body_node = existing_type_checking_if.body[-1]
            insert_line = getattr(last_body_node, "end_lineno", last_body_node.lineno)
            edits.append(
                FileEdit(
                    file_path=file_path,
                    start_line=insert_line,
                    start_col=len(lines[insert_line - 1]),
                    end_line=insert_line,
                    end_col=len(lines[insert_line - 1]),
                    replacement="\n" + indented_import,
                    original_text="",
                )
            )
        else:
            # Need a new `if TYPE_CHECKING:` block
            tc_block = ""
            if not has_type_checking_import:
                tc_block += "from typing import TYPE_CHECKING\n\n"
            tc_block += f"if TYPE_CHECKING:\n{indented_import}\n"

            # Insert after the last top-level import statement in the module
            last_import_line = 1
            for n in tree.body:
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    end_l = getattr(n, "end_lineno", n.lineno)
                    if end_l > last_import_line:
                        last_import_line = end_l

            if last_import_line <= end_line and len(edits) == 1 and edits[0].start_line == 1 and edits[0].replacement == "":
                # Replaced the only/first import at line 1 cleanly without leaving a leading blank line
                prefix_future = "from __future__ import annotations\n\n" if not has_future_annotations else ""
                full_block = prefix_future + tc_block
                edits[0] = FileEdit(
                    file_path=file_path,
                    start_line=1,
                    start_col=0,
                    end_line=end_line + 1 if end_line < len(lines) else end_line,
                    end_col=0 if end_line < len(lines) else len(lines[end_line - 1]),
                    replacement=full_block if end_line < len(lines) else full_block.rstrip("\n"),
                    original_text=edits[0].original_text,
                )
                has_future_annotations = True  # Already emitted at top of file
            else:
                edits.append(
                    FileEdit(
                        file_path=file_path,
                        start_line=last_import_line,
                        start_col=len(lines[last_import_line - 1]),
                        end_line=last_import_line,
                        end_col=len(lines[last_import_line - 1]),
                        replacement="\n\n" + tc_block,
                        original_text="",
                    )
                )

        if not has_future_annotations:
            # Place `from __future__ import annotations` after module docstring / encoding header
            insert_at = 1
            body = getattr(tree, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                doc_end = getattr(body[0], "end_lineno", body[0].lineno)
                insert_at = doc_end + 1
            else:
                while insert_at <= len(lines) and (lines[insert_at - 1].startswith("#") or not lines[insert_at - 1].strip()):
                    insert_at += 1
            if insert_at <= len(lines):
                # Avoid colliding at line 1 if an edit already touches line 1
                touches_insert = any(e.start_line <= insert_at <= e.end_line for e in edits)
                if not touches_insert:
                    edits.append(
                        FileEdit(
                            file_path=file_path,
                            start_line=insert_at,
                            start_col=0,
                            end_line=insert_at,
                            end_col=0,
                            replacement="from __future__ import annotations\n\n",
                            original_text="",
                        )
                    )
                elif edits and edits[0].start_line == insert_at and edits[0].start_col == 0 and edits[0].replacement == "":
                    edits[0] = FileEdit(
                        file_path=edits[0].file_path,
                        start_line=edits[0].start_line,
                        start_col=0,
                        end_line=edits[0].end_line,
                        end_col=edits[0].end_col,
                        replacement="from __future__ import annotations\n",
                        original_text=edits[0].original_text,
                    )

        modified = SourceCodeTransformer.apply_edits(source, edits)
        return modified, edits

    @staticmethod
    def replace_module_target(
        file_path: Path,
        source: str,
        target_line: int,
        old_module: str,
        new_module: str,
    ) -> tuple[str, list[FileEdit]]:
        """Replace the imported module name with a designated alternative module."""
        result = SemanticImportTransformer.transform(
            file_path=file_path,
            source=source,
            target_line=target_line,
            old_module=old_module,
            new_module=new_module,
            strict_match=False,
        )
        if result.fixability == FixabilityStatus.BLOCKED:
            raise SourceTransformationError(
                result.explanation,
                file_path=str(file_path),
                line=target_line,
            )
        return result.modified_source, result.edits

    @staticmethod
    def transform_import_semantically(
        file_path: Path,
        source: str,
        target_line: int,
        old_module: str,
        new_module: str,
        symbol: Optional[str] = None,
        new_symbol: Optional[str] = None,
        project_root: Optional[Path] = None,
        rewrite_references: bool = True,
    ) -> ImportTransformationResult:
        """Surgically and semantically transform an import at exact location with AST reference analysis."""
        return SemanticImportTransformer.transform(
            file_path=file_path,
            source=source,
            target_line=target_line,
            old_module=old_module,
            new_module=new_module,
            symbol=symbol,
            new_symbol=new_symbol,
            project_root=project_root,
            rewrite_references=rewrite_references,
            strict_match=True,
        )

    @staticmethod
    def remove_ignore_comment(
        file_path: Path,
        source: str,
        target_line: int,
    ) -> tuple[str, list[FileEdit]]:
        """Remove a stale or unmatched '# buttress: ignore' comment from the line."""
        lines = source.replace("\r\n", "\n").split("\n")
        if target_line < 1 or target_line > len(lines):
            raise SourceTransformationError(
                f"Line {target_line} out of range (total lines: {len(lines)})",
                file_path=str(file_path),
                line=target_line,
            )

        line_text = lines[target_line - 1]
        pattern = r"\s*#\s*buttress:\s*ignore(?:\[[^\]]*\])?"
        match = re.search(pattern, line_text)
        if not match:
            return source, []

        start_col = match.start()

        # If the comment is the only thing on the line, delete the line
        if line_text[:start_col].strip() == "":
            edit = FileEdit(
                file_path=file_path,
                start_line=target_line,
                start_col=0,
                end_line=target_line + 1 if target_line < len(lines) else target_line,
                end_col=0 if target_line < len(lines) else len(line_text),
                replacement="",
                original_text=line_text,
            )
        else:
            # Inline comment at the end of code:
            # Check if there is another comment directive (such as noqa) after this comment
            rest = line_text[match.end():]
            next_hash = rest.find("#")
            if next_hash != -1:
                end_col = match.end() + next_hash
                replacement = "  "
            else:
                end_col = len(line_text)
                replacement = ""

            edit = FileEdit(
                file_path=file_path,
                start_line=target_line,
                start_col=start_col,
                end_line=target_line,
                end_col=end_col,
                replacement=replacement,
                original_text=line_text[start_col:end_col],
            )

        modified = SourceCodeTransformer.apply_edits(source, [edit])
        return modified, [edit]
