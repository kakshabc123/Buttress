"""Comment-preserving surgical TOML configuration writer for Buttress.

Updates individual keys inside standalone `buttress.toml` or `[tool.buttress]`
inside `pyproject.toml` while preserving comments, blank lines, formatting of
untouched keys, and unrelated tables (`[[contracts]]`, `[[modules]]`, `[project]`, etc.).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

import tomli_w

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from buttress.utils.atomic_write import atomic_write_bytes, locked_file_transaction

_HEADER_RE = re.compile(r"^\s*(\[\[?[^\]]+\]?\]?)\s*(?:#.*)?$")
_KEY_ASSIGN_RE = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*=\s*(.*)$")


def _format_toml_assignment(key: str, value: Any) -> str:
    """Format a single key = value assignment as valid TOML."""
    rendered = tomli_w.dumps({key: value}).rstrip("\n")
    return rendered


def _strip_inline_comment(line: str) -> str:
    """Return content outside TOML string literals for bracket counting."""
    in_single = False
    in_double = False
    escaped = False
    out: list[str] = []
    i = 0
    while i < len(line):
        ch = line[i]
        if escaped:
            escaped = False
            i += 1
            continue
        if ch == "\\" and in_double:
            escaped = True
            i += 1
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            break
        elif not in_single and not in_double:
            out.append(ch)
        i += 1
    return "".join(out)


def _find_value_end_line(lines: list[str], start_idx: int, initial_rhs: str) -> int:
    """Find the inclusive end line index of a possibly multiline TOML value."""
    # Check triple-quoted string spans or multiline brackets
    clean_first = _strip_inline_comment(initial_rhs)
    balance = (
        clean_first.count("[") - clean_first.count("]")
        + clean_first.count("{") - clean_first.count("}")
    )
    triple_double = initial_rhs.count('"""') % 2 == 1
    triple_single = initial_rhs.count("'''") % 2 == 1

    idx = start_idx
    while (balance > 0 or triple_double or triple_single) and idx + 1 < len(lines):
        idx += 1
        line = lines[idx]
        if triple_double:
            if '"""' in line and line.count('"""') % 2 == 1:
                triple_double = False
            continue
        if triple_single:
            if "'''" in line and line.count("'''") % 2 == 1:
                triple_single = False
            continue
        cleaned = _strip_inline_comment(line)
        balance += cleaned.count("[") - cleaned.count("]") + cleaned.count("{") - cleaned.count("}")
    return idx


def _extract_inline_comment(line: str) -> str:
    """Extract trailing `# comment` outside quotes on a single-line assignment."""
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return "  " + line[idx:].strip()
    return ""


def _locate_target_span(lines: list[str], is_pyproject: bool) -> tuple[int, int, bool]:
    """Locate `[start, end)` line slice representing Buttress root config table.

    Returns (start_idx, end_idx, header_exists).
    For `buttress.toml`, targets either `[buttress]` if present or root lines
    before the first table header `[section]` / `[[array]]`.
    For `pyproject.toml`, targets `[tool.buttress]` until the next table header.
    """
    section_names: list[tuple[int, str]] = []
    for idx, line in enumerate(lines):
        m = _HEADER_RE.match(line)
        if m:
            section_names.append((idx, m.group(1).strip()))

    if is_pyproject:
        for i, (line_idx, hdr) in enumerate(section_names):
            if hdr == "[tool.buttress]":
                end_idx = section_names[i + 1][0] if i + 1 < len(section_names) else len(lines)
                return line_idx + 1, end_idx, True
        return len(lines), len(lines), False

    for i, (line_idx, hdr) in enumerate(section_names):
        if hdr == "[buttress]":
            end_idx = section_names[i + 1][0] if i + 1 < len(section_names) else len(lines)
            return line_idx + 1, end_idx, True

    # Standard standalone buttress.toml puts root scalar/list keys before first table header
    end_idx = section_names[0][0] if section_names else len(lines)
    return 0, end_idx, True


def patch_toml_keys_preserving_comments(
    original_text: str,
    updates: dict[str, Any],
    *,
    is_pyproject: bool = False,
) -> str:
    """Surgically update specified keys in TOML text while preserving comments & unrelated tables."""
    normalized_text = original_text.replace("\r\n", "\n")
    lines = normalized_text.split("\n") if normalized_text else []
    if lines and lines[-1] == "":
        lines.pop()

    start_idx, end_idx, header_exists = _locate_target_span(lines, is_pyproject=is_pyproject)
    if is_pyproject and not header_exists:
        if lines and lines[-1].strip() != "":
            lines.append("")
        lines.append("[tool.buttress]")
        start_idx = len(lines)
        end_idx = len(lines)

    prefix = lines[:start_idx]
    section_lines = lines[start_idx:end_idx]
    suffix = lines[end_idx:]

    handled: set[str] = set()
    new_section: list[str] = []
    i = 0
    while i < len(section_lines):
        line = section_lines[i]
        m = _KEY_ASSIGN_RE.match(line)
        if m:
            key = m.group(1)
            rhs = m.group(2)
            span_end = _find_value_end_line(section_lines, i, rhs)
            if key in updates:
                handled.add(key)
                val = updates[key]
                if val is None:
                    i = span_end + 1
                    continue
                inline_comment = _extract_inline_comment(line) if span_end == i else ""
                formatted = _format_toml_assignment(key, val)
                if inline_comment and "\n" not in formatted:
                    formatted = f"{formatted}{inline_comment}"
                new_section.extend(formatted.split("\n"))
                i = span_end + 1
                continue
        new_section.append(line)
        i += 1

    # Append new keys at the end of the target span (before trailing blank lines in that span)
    insert_pos = len(new_section)
    while insert_pos > 0 and new_section[insert_pos - 1].strip() == "":
        insert_pos -= 1

    additions: list[str] = []
    for key, val in updates.items():
        if key not in handled and val is not None:
            additions.extend(_format_toml_assignment(key, val).split("\n"))

    if additions:
        new_section = new_section[:insert_pos] + additions + new_section[insert_pos:]

    combined = prefix + new_section + suffix
    result = "\n".join(combined) + "\n" if combined else ""
    # Verify syntactic validity before returning
    tomllib.loads(result)
    return result


def atomic_update_toml_preserving_comments(
    config_path: Path,
    updates: dict[str, Any],
    *,
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Update top-level / [tool.buttress] settings keys atomically preserving comments."""
    target = config_path.resolve()
    is_pyproject = target.name == "pyproject.toml"

    with locked_file_transaction(target, timeout=timeout):
        original = target.read_text(encoding="utf-8") if target.is_file() else ""
        patched = patch_toml_keys_preserving_comments(
            original,
            updates,
            is_pyproject=is_pyproject,
        )
        parsed = tomllib.loads(patched) if patched.strip() else {}

        def _verify(raw: bytes) -> None:
            tomllib.loads(raw.decode("utf-8"))

        atomic_write_bytes(target, patched.encode("utf-8"), validate_func=_verify)
        return dict(parsed)
