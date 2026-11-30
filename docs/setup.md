# Setup and Installation Guide

This guide walks through installing Buttress, configuring Python development environments with `uv` or `pip`, initializing single-package and multi-package repositories, migrating from legacy `tach.toml` configs, configuring environment variables, and launching the local Web UI.

## 1. Prerequisites

- **Python Runtime:** CPython `3.10`, `3.11`, `3.12`, `3.13`, or `3.14` available on `PATH`.
- **Git (Optional):** Required for differential analysis (`buttress diff`, `buttress architecture diff`), baseline commit comparisons, and `buttress test` blast-radius computation.
- **Package Manager:** `uv` (recommended for contributors) or standard `pip` / `venv`.
- **Modern Browser (Optional):** Chromium, Firefox, or WebKit if launching the local Web UI via `buttress show`.

## 2. Installing Buttress

### Option A: Using `uv` (Recommended for Contributors)

```bash
git clone https://github.com/v3ravani/buttress.git
cd buttress
uv sync --extra dev
```

Verify execution through the managed environment:

```bash
uv run buttress --version
uv run buttress doctor
```

### Option B: Using Standard `pip` and Virtual Environments

Create and activate an isolated virtual environment:

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
```

Install the package depending on your use case:

```bash
# 1. Core runtime from PyPI (CLI, SDK, Static Analyzer, Auto-Remediation, Web UI):
pip install buttress

# 2. Or editable install from a local git clone:
pip install -e .

# 2. Core + Test runner extras (pytest, pytest-cov):
pip install -e ".[test]"

# 3. Core + Headless browser E2E testing (Playwright):
pip install -e ".[e2e]"
playwright install chromium

# 4. Full contributor environment (linting, strict typing, unit & E2E tests):
pip install -e ".[dev]"
playwright install chromium
```

### Installing into an External Target Repository

If you want to analyze another local repository while keeping Buttress isolated in its own environment or editable checkout:

```bash
buttress check --root /path/to/target-repository
```

Or install Buttress inside the target repository's virtualenv as a dev dependency.

## 3. Project Initialization & Discovery

Navigate to the root of your Python repository and initialize configuration:

```bash
buttress init
```

`buttress init` inspects your directory layout (both `src/` layouts and flat top-level packages), detects packages containing `__init__.py`, and writes a commented `buttress.toml`.

For an interactive setup wizard covering source roots, exclusions, strictness, and starter contracts:

```bash
buttress configure
```

### Migrating from `tach.toml` or `pyproject.toml`

If your repository currently uses a legacy `tach.toml` policy file or stores settings in `[tool.buttress]`:

```bash
buttress config migrate --from-tach tach.toml
buttress config validate
```

Validate resolved configuration across all precedence tiers at any time (and test named `[profiles.<name>]` overlays with `--profile`):

```bash
buttress config show
buttress --profile ci config show
buttress config validate
buttress check --profile ci
```

Configuration merges in deterministic precedence order:
1. CLI runtime overrides (`--root`, `--config`, `--cache-dir`, `--strict-analysis` / `--no-strict-analysis`)
2. `BUTTRESS_*` environment variables (for example `BUTTRESS_STRICT`)
3. Named `[profiles.<name>]` overlay selected via `--profile` (or SDK `profile=`)
4. Project root configuration (`buttress.toml` / `[tool.buttress]`) merged over `includes`
5. Built-in `ButtressConfig` defaults

## 4. Directory Layout & Runtime Artifacts

Once initialized and scanned, Buttress manages these files and directories relative to the project root:

| Artifact | Committed to Git? | Purpose |
| --- | --- | --- |
| `buttress.toml` | Yes | Declarative project roots, contracts, module policies, profiles, and plugin paths. |
| `buttress.baseline.json` | Yes (if used) | Fingerprinted architectural debt snapshot for zero-regression gating. |
| `.buttress/cache/metadata.sqlite3` | No (`.gitignore`) | Incremental SQLite AST & file-hash cache keyed by `cache_dir`. |
| `.buttress/backups/<tx_id>/` | No (`.gitignore`) | Mirrored pre-remediation `.bak` snapshots for reversible `--undo`. |
| `.buttress/remediation_history.json` | No (`.gitignore`) | Transactional audit log of applied and rolled-back AST remediations. |

Ensure `.buttress/` and `*.tmp` are listed in your repository's `.gitignore` (see Buttress's `.gitignore` for an example).

## 5. Pre-Commit Hook & Pytest Integration Setup

### Pre-Commit Hook

Install the local Git hook definition into `.pre-commit-config.yaml`:

```bash
buttress install pre-commit
pre-commit install
```

### Pytest Impact Filter

Once Buttress is installed in the test environment, the `pytest11` plugin entry point activates automatically when requested:

```bash
pytest --buttress-impact --buttress-base HEAD~1
```

## 6. Monorepo & Multi-Package Workspace Setup

For monorepos organizing services or internal libraries across distinct directories, declare explicit `[[workspaces]]` entries alongside global `source_roots` in `buttress.toml`:

```toml
source_roots = ["packages/core/src", "packages/billing/src"]
project_packages = ["core_kernel", "billing_service"]

[[workspaces]]
name = "core"
path = "packages/core"
packages = ["core_kernel"]
source_roots = ["src"]

[[workspaces]]
name = "billing"
path = "packages/billing"
packages = ["billing_service"]
source_roots = ["src"]
```

## 7. Launching and Using the Local Web UI

Start the local server bound strictly to loopback (`127.0.0.1`):

```bash
buttress show
```

Useful launch flags:

- `buttress show --port 8765`: Bind a predictable port for bookmarked local development.
- `buttress show --no-browser`: Start the HTTP server without spawning a browser tab (useful inside SSH/WSL or devcontainers).
- `buttress show --root /path/to/repo`: Inspect a repository located outside the current working directory.

Only loopback interfaces (`127.0.0.1`, `localhost`, `::1`) are allowed for `--host`.

## 8. Next Steps

- Understand environment constraints in [requirements.md](requirements.md).
- Configure architectural rules in [contracts.md](contracts.md).
- Explore every CLI flag in [cli.md](cli.md).
- Read [testing.md](testing.md) before opening pull requests.
