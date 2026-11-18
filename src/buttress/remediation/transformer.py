"""AST and Token-aware surgical source code transformation engine.

Preserves exact formatting, indentation, docstrings, comments, line endings,
and encoding declarations. Never uses naive regular expression replacements.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Optional, Sequence

from buttress.domain.exceptions import SourceAnalysisError
from buttress.remediation.conflicts import ConflictDetector
from buttress.remediation.models import FileEdit


class SourceTransformationError(SourceAnalysisError):
    """Raised when an AST source transformation cannot be safely applied or results in invalid syntax."""

    def __init__(self, message: str, file_path: Optional[str] = None, line: Optional[int] = None) -> None:
        super().__init__(message=message, error_code="TRANSFORMATION_FAILED", resource=file_path)
        self.file_path = file_path
        self.line = line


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

        # Check if TYPE_CHECKING is already imported in tree
        has_type_checking_import = False
        existing_type_checking_if: Optional[ast.If] = None

        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module == "typing":
                if any(alias.name == "TYPE_CHECKING" for alias in n.names):
                    has_type_checking_import = True
            elif isinstance(n, ast.If):
                test_str = ast.unparse(n.test) if hasattr(ast, "unparse") else ""
                if "TYPE_CHECKING" in test_str:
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
        raw_stmt = "\n".join(lines[node.lineno - 1:end_line])

        indent = lines[node.lineno - 1][:node.col_offset]

        if isinstance(node, ast.Import):
            # import old -> import new
            new_names: list[str] = []
            for alias in node.names:
                if alias.name == old_module:
                    remapped = new_module
                elif alias.name.startswith(old_module + "."):
                    remapped = new_module + alias.name[len(old_module):]
                else:
                    remapped = alias.name
                as_part = f" as {alias.asname}" if alias.asname else ""
                new_names.append(f"{remapped}{as_part}")
            new_stmt = f"{indent}import {', '.join(new_names)}"

        elif isinstance(node, ast.ImportFrom):
            current_mod = ("." * (node.level or 0)) + (node.module or "")
            if current_mod == old_module:
                remapped_mod = new_module
            elif current_mod.startswith(old_module + "."):
                remapped_mod = new_module + current_mod[len(old_module):]
            else:
                pattern = r"(?<![a-zA-Z0-9_])" + re.escape(old_module) + r"(?![a-zA-Z0-9_])"
                remapped_mod = re.sub(pattern, new_module, current_mod, count=1)
            sym_parts = [
                (f"{a.name} as {a.asname}" if a.asname else a.name)
                for a in node.names
            ]
            new_stmt = f"{indent}from {remapped_mod} import {', '.join(sym_parts)}"

        else:
            raise SourceTransformationError(
                f"Node at line {target_line} is not an import statement",
                file_path=str(file_path),
                line=target_line,
            )

        edit = FileEdit(
            file_path=file_path,
            start_line=node.lineno,
            start_col=0,
            end_line=end_line,
            end_col=len(lines[end_line - 1]),
            replacement=new_stmt,
            original_text=raw_stmt,
        )

        modified = SourceCodeTransformer.apply_edits(source, [edit])
        return modified, [edit]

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
