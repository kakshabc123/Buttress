# Setup and Installation Guide

This guide covers installing Buttress, configuring development environments with `uv` or `pip`, initializing a project, and verifying the installation.

## 1. Prerequisites

- Python `3.10` or newer installed and available on `PATH`.
- Git installed if using diff-based checks or test impact analysis.
- Optional: `uv` package manager for reproducible environment management.

## 2. Installing Buttress

### Using `uv` (Recommended for Contributors)

```bash
git clone https://github.com/v3ravani/buttress.git
cd buttress
uv sync --extra dev
```

Run commands inside the managed environment using `uv run`:

```bash
uv run buttress --version
```

### Standard `pip` Installation

From a local clone (editable or standard):

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

For minimal runtime usage without test or lint tooling:

```bash
pip install -e .
```

To install browser automation binaries for running `tests/e2e/`:

```bash
pip install -e ".[e2e]"
playwright install chromium
```

## 3. Quick Project Initialization

Navigate to the target Python repository root and run:

```bash
buttress init
```

This creates a baseline `buttress.toml` configuration file based on discovered source roots and top-level packages. You can also use the interactive configurator:

```bash
buttress configure
```

To install the Git pre-commit hook configuration:

```bash
buttress install pre-commit
```

## 4. Environment Diagnostics

Verify that Buttress, Python, cache storage, and optional tools are functioning properly:

```bash
buttress doctor
buttress config validate
```

## 5. Launching the Web UI

Start the local monochrome dashboard against the current repository:

```bash
buttress show
```

By default `buttress show` binds to `127.0.0.1` on port `8765` (or the next free port) and opens the browser. Use `--no-browser` in headless terminals or specify a custom port with `--port`:

```bash
buttress show --port 8765 --no-browser
```

Only loopback bind hosts (`127.0.0.1`, `localhost`, `::1`) are permitted.

## 6. Next Steps

- Define rules in [contracts.md](contracts.md).
- Review CLI options in [cli.md](cli.md).
- Inspect the test suite instructions in [testing.md](testing.md).
