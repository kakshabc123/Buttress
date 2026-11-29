# CLI Command Reference

The `buttress` CLI (`src/buttress/cli/entrypoint.py`) supports flexible placement of global flags before or after subcommands (`buttress check --root ./repo` and `buttress --root ./repo check` behave identically).

## 1. Global Options

| Flag | Description |
| --- | --- |
| `-c`, `--config PATH` | Explicit path to `buttress.toml` or `pyproject.toml`. |
| `-r`, `--root PATH` | Project root directory (defaults to current working directory). |
| `-v`, `--verbose` | Enable verbose output and diagnostic stack traces on errors. |
| `-q`, `--quiet` | Suppress non-essential console output; display only violations or errors. |
| `--no-cache` | Bypass reading or writing `.buttress/cache` during the invocation. |
| `--cache-dir PATH` | Override cache directory location. |
| `--version` | Show installed Buttress version (`0.2.0a1`) and exit. |
| `-h`, `--help` | Show CLI help for the root command or subcommand. |

## 2. Standard Exit Codes

| Exit Code | Meaning | Triggering Condition |
| --- | --- | --- |
| `0` | Success | Command completed cleanly without blocking architectural violations. |
| `1` | Architectural Violation | Active contract or module boundary violations detected (respects `treat_warnings_as_errors` and baseline filtering). |
| `2` | Invalid CLI Usage | Missing arguments, unknown flags, or Click parameter validation failure. |
| `3` | Configuration Error | Malformed TOML, missing configuration, invalid contract syntax, or semantic validation error (`ConfigurationError`). |
| `4` | Analysis Incomplete / Failed | Source parse error, graph construction failure, or evaluation error (`SourceAnalysisError`, `ResolutionError`, `GraphError`, `ContractEvaluationError`). |
| `5` | Operational Error | Infrastructure, VCS, IO, remediation transaction, or unexpected failure (`InfrastructureError`, `ButtressError`). |
| `130` | Interrupted | Execution cancelled via `KeyboardInterrupt` (Ctrl+C). |

## 3. Core Commands

| Command | Summary | Key Flags |
| --- | --- | --- |
| `buttress init` | Auto-discover Python source roots and initialize `buttress.toml`. | `--force`, `--root` |
| `buttress configure` | Interactive guided configuration builder for project roots and contracts. | `--root` |
| `buttress scan` | Scan source files, extract imports, and report graph inventory metrics. | `--force`, `--json` |
| `buttress check` | Evaluate all architectural contracts and module policies against the dependency graph. | `--json`, `--baseline`, `--diff`, `--base-ref`, `--head-ref`, `--profile` |
| `buttress check-external` | Verify Python imports against declared dependencies in `pyproject.toml` / requirements files. | `--manifest`, `--include-dev`, `--include-optional`, `--strict-conditional`, `--json` |
| `buttress explain` | Explain contract rule semantics or diagnose a specific finding or import edge. | `--source`, `--target`, `--json` |
| `buttress show` | Launch the local loopback web UI server and REST API (`UI 2.0`). | `--host` (loopback only), `--port`, `--no-browser` |
| `buttress doctor` | Verify Python environment, configuration validity, cache health, and installed plugins. | `--json` |

## 4. Architecture, Graph, and Dependency Commands

| Command | Summary |
| --- | --- |
| `buttress architecture layers` | Render layered architecture topology tree for declared `layers` contracts. |
| `buttress architecture diff` | Compare dependency graph differences across Git revisions (`--base-ref`, `--head-ref`). |
| `buttress diff` | Show import graph additions, removals, and net violation drift relative to Git references. |
| `buttress graph` | Output module dependency topology in DOT, Mermaid, or JSON (`--format dot|mermaid|json`). |
| `buttress map` | Inspect module dependency mappings, coupling metrics, and package containment. |
| `buttress report` | Generate architecture compliance reports (`json`, `sarif`, `dot`, `mermaid`, `plain`, or output file). |
| `buttress deadcode scan` | Detect unreferenced modules or orphaned Python source files across project packages. |
| `buttress test` | Compute affected downstream modules and minimal `pytest` targets from working-tree or ref diffs. |

## 5. Remediation, Sync, Baseline, Config, and Maintenance Groups

| Group / Command | Subcommands / Flags | Description |
| --- | --- | --- |
| `buttress fix` | `--scope`, `--apply`, `--rule`, `--history`, `--undo TX_ID`, `--json` | Preview LibCST auto-remediation diffs, apply atomic transactions, list history, or roll back by `TX_ID`. |
| `buttress mod` | Interactive / declarative helper | Manage explicit `[[modules]]` dependency boundaries in `buttress.toml`. |
| `buttress sync` | `--apply`, `--prune`, `--add` | Synchronize actual detected imports with `[[modules]]` `depends_on` declarations in `buttress.toml`. |
| `buttress contracts` | `list`, `audit` (`--json`) | List configured contracts and audit for rule conflicts, ineffective rules, or stale inline ignores. |
| `buttress baseline` | `create`, `update`, `diff`, `inspect` | Create, refresh, diff against, or inspect the fingerprinted `buttress.baseline.json` file. |
| `buttress config` | `show`, `validate`, `schema`, `migrate` | Inspect resolved configuration, validate semantics, print JSON schema, or migrate from `tach.toml`. |
| `buttress cache` | `status`, `verify`, `clear` | Inspect `.buttress/cache` SQLite store statistics, verify integrity, or purge cached AST entries. |
| `buttress install` | `pre-commit` | Write or verify Buttress hook definitions inside `.pre-commit-config.yaml`. |
