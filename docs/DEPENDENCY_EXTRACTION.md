# Dependency Extraction Architecture

This document traces how Buttress discovers Python modules, extracts static/dynamic imports and inline suppressions, caches per-file parse metadata, and resolves imports into project, stdlib, external, or unresolved targets.

Related docs: [Dependency Graph](DEPENDENCY_GRAPH.md), [Data Flow](data-flow.md).

---

## 1. Pipeline Overview

`ProjectScanner.scan()` (`src/buttress/analysis/scanner.py`) orchestrates extraction and resolution in three stages:

```mermaid
flowchart LR
    A["Config (source_roots, exclude_patterns)"] --> B["SourceInventoryScanner.scan_project()"]
    B --> C["Project.modules + SourceFile inventory"]
    C --> D{"Cache hit? (path, hash, module, rel_path)"}
    D -- "Hit" --> E["Load CachedFileData"]
    D -- "Miss" --> F["extract_source_imports() (AST + LibCST)"]
    F --> G["Store in SQLite CacheManager"]
    E --> H["ImportResolver.resolve()"]
    G --> H
    H --> I["ScanResult (all_imports, external, unresolved, dynamic, suppressions)"]
```

---

## 2. Stage 1 — Module & File Discovery (`discovery.py`)

`SourceInventoryScanner` (`src/buttress/analysis/discovery.py`) walks each configured `source_root`:

1. **Exclusion Matching:** Compiles `exclude_patterns` using `pathspec` (gitignore-style matching) and skips matching directories/files (such as `tests/**`, `.venv/**`, `__pycache__/**`).
2. **Module Naming:** Maps `.py` files relative to each `source_root` into dotted Python module identifiers:
   - `pkg/__init__.py` -> module `pkg` (`is_package = True`)
   - `pkg/sub/mod.py` -> module `pkg.sub.mod` (`is_package = False`)
3. **Content Hashing:** `compute_file_sha256(path)` computes SHA-256 digests for cache validation and stale-file detection.
4. **Output:** Produces a `Project` domain object containing `modules: dict[str, Module]` and `SourceFile` entries (`path`, `relative_path`, `content_hash`).

---

## 3. Stage 2 — AST & LibCST Extraction (`extractor.py`)

`extract_source_imports()` (`src/buttress/analysis/extractor.py`) parses each source file using Python's `ast` module via `ImportExtractorVisitor(ast.NodeVisitor)`, paired with comment extraction:

### 3.1 Import Context Classification

`ImportExtractorVisitor` tracks nesting depth across blocks to classify each `ImportStatement`:

| AST Construct | Context Flag / Behavior |
| --- | --- |
| `if TYPE_CHECKING:` / `if typing.TYPE_CHECKING:` | Sets `is_type_checking = True` (`_type_checking_depth > 0`). |
| `if sys.version_info ...:` / `if sys.platform ...:` | Sets `is_conditional = True` (`_conditional_depth > 0`). |
| Try body with a matching handler (`ImportError`, `ModuleNotFoundError`, `Exception`, `BaseException`, or a tuple containing one; bare `except` also matches), including Python 3.11+ `except*` | Marks imports in the try body `is_conditional = True`; handler, `else`, and `finally` imports do not inherit that handler's conditional context. Unknown exception aliases and unrelated exception types do not make the try body conditional. |
| Function/method body (`def` / `async def`) | Marks imports inside callables as lazy/function-scoped (`is_lazy = True`). |
| `importlib.import_module("...")` / `__import__("...")` (`visit_Call`) | Extracts string-literal targets as `is_dynamic = True` (or records dynamic call sites when non-literal). |
| Multi-line `import` / `from ... import (...)` | `_attach_import_line_spans()` records `(start_line, end_line)` bounds so inline comments on closing parentheses or intermediate lines match the enclosing statement. |

### 3.2 Inline Suppressions

- `extract_inline_suppressions()` and `extract_inline_suppressions_libcst()` scan comments matching `# buttress: ignore` (optionally scoped with `[RuleName]` and reason/expiry metadata).
- Statement-level suppressions bind to any `ImportStatement` whose `line_span` encompasses the comment line.

---

## 4. Stage 3 — SQLite Parse Cache (`scanner.py` & `infrastructure/cache/`)

When `CacheManager` is enabled:

- Cache entries are stored in `.buttress/cache/metadata.sqlite3` (`SCHEMA_VERSION = "2"`).
- Entries are keyed by `(file_path, content_hash, source_module, relative_path)` so identical file contents moved across modules or source roots never return stale module identifiers.
- Corrupt or unreadable SQLite databases are quarantined/rebuilt transparently so `scan()` remains resilient.

---

## 5. Stage 4 — Import Resolution (`resolver.py`)

`ImportResolver.resolve(statement)` (`src/buttress/analysis/resolver.py`) classifies every extracted `ImportStatement`:

1. **Relative Imports (`_resolve_relative_import`):**
   - Computes the anchor package from `source_module` (accounting for whether the source file is `__init__.py` or a submodule) and `statement.level` (`from .foo`, `from ..bar`).
   - Relative imports whose level escapes past the top-level package remain unresolved (`resolved_target = None`).
2. **Absolute Imports (`_resolve_absolute_import`):**
   - Checks `is_project_module()` against discovered `project.modules` and package prefixes (excluding unverified descendants outside discovered project files).
   - Checks `is_stdlib()` via `stdlib.py` (`sys.stdlib_module_names` on Python 3.10+).
   - Checks `is_external()` via `ExternalDependencyResolver` (installed distributions / third-party packages, excluding editable-installed local project packages from `ScanResult.external_imports`).
3. **Strict Unresolved Handling:**
   - Unresolved internal imports are collected in `ScanResult.unresolved_imports`.
   - Under `strict = true` (default in `ButtressConfig`), `AnalysisService.enforce_strict_analysis()` fails CLI/SDK/REST checks with exit code `4` / HTTP `422`, exempting `is_conditional = True` fallback imports and sibling monorepo workspace packages during `--workspace` runs.

---

## 6. Known Limitations

- Dynamic imports with non-literal expressions (`importlib.import_module(var_name)`) are flagged as `dynamic` sites rather than resolved to concrete graph edges.
- Star imports (`from pkg import *`) create a module-level dependency edge to `pkg` without statically expanding every re-exported symbol name.
