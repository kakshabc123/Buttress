# System Requirements and Environment Constraints

This document details verified runtime versions, Python package dependencies, optional test extras, operating system guarantees, security boundaries, and scale benchmarks for Buttress `0.2.0a1`.

## 1. Runtime & Platform Requirements

| Component | Minimum / Supported | Verification Details |
| --- | --- | --- |
| Python Interpreter | CPython `>= 3.10` | `pyproject.toml` specifies `requires-python = ">=3.10"`. Classifiers cover Python `3.10` through `3.14`. `tomli` is pulled automatically when `python_version < '3.11'`. |
| Operating Systems | Windows, Linux, macOS | Cross-platform path handling via `pathlib.Path`, POSIX normalization (`as_posix()`), case-safe matching, and cross-platform file locks in `src/buttress/utils/`. |
| Git Binary (Optional) | Any modern Git (`git` in `PATH`) | Used by `GitAdapter` (`src/buttress/infrastructure/vcs/git_adapter.py`) for `diff`, `architecture diff`, and `test` impact analysis. Core scanning and checking operate cleanly without Git. |
| Web Browser (Optional) | Chromium, Firefox, Edge, Safari | Required only for the `buttress show` web interface. UI assets use standard HTML5, CSS custom properties, Canvas 2D, and vanilla ES6 modules with zero build step. |

## 2. Core Runtime Dependencies

All runtime packages are declared in `pyproject.toml` under `[project.dependencies]`:

| Package | Version Specifier | Purpose in Buttress |
| --- | --- | --- |
| `click` | `>= 8.1.0` | Root CLI group, subcommands, argument reordering, and deterministic exit code translation. |
| `rich` | `>= 13.0.0` | Formatted terminal tables, tree visualizations, colorized diff previews, and doctor diagnostics. |
| `pydantic` | `>= 2.5.0` | Strict validation for `ButtressConfig`, `ModuleConfig`, `WorkspaceConfig`, and JSON Schema export (`buttress config schema`). |
| `grimp` | `>= 3.2.0` | Python module graph construction, path search, package containment, and cycle primitives. |
| `libcst` | `>= 1.1.0` | Concrete Syntax Tree extraction and comment/whitespace-preserving AST remediation edits. |
| `tomli-w` | `>= 1.0.0` | Canonical TOML writing for `init`, configuration templates, and schema serialization. |
| `tomli` | `>= 2.0.0` (`py < 3.11`) | Backport TOML parser for Python 3.10 (`tomllib` from stdlib is used on Python 3.11+). |
| `pathspec` | `>= 0.11.0` | Gitignore-style glob evaluation for `exclude_patterns` during source discovery. |
| `networkx` | `>= 3.0` | Strongly connected components, coupling centrality, and topological layering analysis. |
| `packaging` | `>= 21.0` | PEP 508 requirement parsing when cross-checking third-party imports in `buttress check-external`. |

## 3. Optional Extra Dependencies

| Extra Group | Included Packages | Intended Audience |
| --- | --- | --- |
| `test` | `pytest >= 7.0.0`, `pytest-cov >= 4.0.0` | Running unit, regression, security, and coverage suites. |
| `e2e` | `playwright >= 1.40.0` | Running live Chromium UI tests in `tests/e2e/test_browser_audit.py`. |
| `dev` | `pytest`, `pytest-cov`, `playwright`, `ruff`, `mypy` | Full contributor setup matching CI gates (`ruff check`, `mypy --strict`, `pytest`, Playwright). |

## 4. Storage, Memory & Performance Characteristics

- **Offline Operation:** Zero network requests are initiated during scanning, checking, graph building, remediation, or server operation. External GitHub links in Help/About open only when clicked explicitly by the user in their browser.
- **SQLite Cache Footprint:** Incremental parse metadata is stored locally in `.buttress/cache/buttress_cache.db` (override via `cache_dir` or `--cache-dir`, or bypass with `--no-cache`).
- **Tarjan SCC Recursion Limit:** Large cyclic graphs are decomposed safely without triggering Python recursion limit errors (`tests/unit/test_large_repo_benchmark.py` verifies synthetic graphs with 1,000+ modules and 3,000+ edges).

## 5. Security & Sandboxing Guarantees

- `buttress show` rejects non-loopback bind hosts (`127.0.0.1`, `localhost`, `::1` only).
- HTTP handlers enforce `Host` validation, `Origin` CSRF validation, strict non-wildcard `OPTIONS` CORS preflight, 10 MB request body caps, and strict `Content-Security-Policy` headers.
- All file writes (`buttress.toml`, baselines, remediation patches, history ledger) use atomic temp-file writes and project-root `Path.relative_to()` sandboxing.
