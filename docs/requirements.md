# System Requirements and Environment Constraints

This document specifies the runtime requirements, core dependencies, optional development extras, and platform assumptions verified for Buttress `0.2.0a1`.

## 1. Runtime Requirements

| Component | Requirement | Notes |
| --- | --- | --- |
| Python Interpreter | CPython `>= 3.10` | Tested with `3.10`, `3.11`, `3.12`, and `3.14` (`pyproject.toml` `requires-python = ">=3.10"`) |
| Operating Systems | Windows, Linux, macOS | Cross-platform path normalization and file locking via `utils/path_utils.py` and `utils/atomic_write.py` |
| Version Control (Optional) | `git` binary in `PATH` | Required for differential analysis (`buttress diff`), baseline comparison against commits, and `buttress test` impact analysis |
| Web Browser (Optional) | Modern Chromium, Firefox, or WebKit | Required to view the local web dashboard served by `buttress show` |

## 2. Core Runtime Dependencies

Declared in `pyproject.toml`:

| Package | Version Constraint | Role in Buttress |
| --- | --- | --- |
| `click` | `>= 8.1.0` | CLI command tree, option parsing, and exit code translation |
| `rich` | `>= 13.0.0` | Console tables, layer trees, progress bars, and diagnostic panels |
| `pydantic` | `>= 2.5.0` | Typed configuration validation (`ButtressConfig`, `ModuleConfig`, `WorkspaceConfig`) |
| `grimp` | `>= 3.2.0` | Python module graph construction, path finding, and cycle computation |
| `libcst` | `>= 1.1.0` | Concrete Syntax Tree parsing for exact, comment-preserving remediation transforms |
| `tomli-w` | `>= 1.0.0` | TOML serialization and configuration file generation |
| `tomli` | `>= 2.0.0` | TOML parsing compatibility when needed alongside stdlib `tomllib` |
| `pathspec` | `>= 0.11.0` | `.gitignore` and `exclude_patterns` glob matching |
| `networkx` | `>= 3.0` | Architectural cycle and centrality metric computations |
| `packaging` | `>= 21.0` | Requirement specifier parsing for external dependency verification |

## 3. Optional Dependency Groups

| Extra | Packages | Purpose |
| --- | --- | --- |
| `test` | `pytest >= 7.4.0`, `pytest-cov >= 4.1.0` | Running unit and integration test suites with coverage reporting |
| `e2e` | `playwright >= 1.40.0` | Running live headless browser E2E verification (`tests/e2e/`) |
| `dev` | `pytest`, `pytest-cov`, `mypy >= 1.8.0`, `ruff >= 0.3.0`, `pre-commit >= 3.6.0` | Full contributor workflow including strict static typing (`mypy --strict`) and linting |

## 4. Network and Security Constraints

- The local HTTP server (`buttress show`) binds strictly to loopback hosts (`127.0.0.1`, `localhost`, or `::1`). Non-loopback bind addresses raise `SecurityError`.
- Incoming requests enforce both loopback `Host` header validation (DNS rebinding guard) and loopback `Origin` validation (CSRF guard).
- Write operations (configuration updates, contract CRUD, remediation application, and baseline persistence) never accept shell commands over HTTP and enforce project-root sandboxing via `Path.relative_to()` checks.
- No telemetry or remote cloud calls are initiated by the analyzer, CLI, or web backend.

## 5. Performance and Scale Envelope

- Incremental AST and content-hash caching (`SQLiteCacheStore` under `.buttress/cache/`) accelerates repeated `scan` and `check` invocations when files are unchanged.
- Verified stress tests (`tests/unit/test_large_repo_benchmark.py`) exercise synthetic graphs of 1,000+ modules and 3,000+ edges.
