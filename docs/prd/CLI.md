# Buttress — Command Line Interface Specification

**Product:** Buttress  
**Document:** CLI Specification  
**Primary Interface:** Command Line Interface  
**Distribution:** PyPI  
**Command:** `buttress`  
**Stage:** Stage 1  
**Frontend:** Not included in Stage 1

---

# 1. CLI Philosophy

Buttress must provide a professional, intuitive and feature-complete command-line experience.

The CLI is not merely a wrapper around the analysis engine. It is the primary interface through which developers interact with Buttress.

It must support both simple everyday usage and advanced architectural analysis workflows.

The design must follow these principles:

1. Simple commands for common operations.
2. Consistent naming and behaviour across commands.
3. Helpful explanations instead of cryptic error messages.
4. Safe defaults that never modify project configuration unexpectedly.
5. Powerful options for advanced users.
6. Machine-readable output for automation.
7. Consistent exit codes for scripts and CI/CD.
8. Useful progress reporting for large repositories.
9. Full support for monorepositories and multiple workspaces.
10. No duplicated business logic inside CLI commands.

The CLI must call the application services defined in `ARCHITECTURE.md`.

It must not implement source analysis, graph traversal or contract evaluation independently.

# 2. Installation

Buttress must be installable through PyPI.

## 2.1 Standard installation

```bash
pip install buttress
```

## 2.2 Development installation

Using pip:

```bash
pip install -e ".[dev]"
```

Using uv:

```bash
uv add --dev buttress
```

The exact development-extra configuration will be established in `pyproject.toml`.

## 2.3 Optional integrations

Optional extras may be provided for capabilities that do not need to be installed by every user.

Examples:

```bash
pip install "buttress[pytest]"
pip install "buttress[dev]"
pip install "buttress[all]"
```

The core CLI, import analysis, contracts, configuration and reporting must work without optional frontend dependencies.

Stage 1 must not require FastAPI, Uvicorn or any browser-based interface.

## 2.4 Verify installation

```bash
buttress --version
```

Expected:

```text
Buttress 0.x.x
Python 3.x.x
Platform: ...
```

Also support:

```bash
python -m buttress --version
```

The executable and Python module entry points must behave consistently.

# 3. Command Structure

Buttress must use a consistent command hierarchy.

The following is the proposed Stage 1 command surface.

```text
buttress
│
├── init
├── configure
│
├── scan
├── check
├── explain
│
├── report
├── map
├── graph
│
├── sync
├── check-external
│
├── baseline
│   ├── create
│   ├── update
│   ├── diff
│   └── inspect
│
├── test
│
├── deadcode
│   └── scan
│
├── config
│   ├── validate
│   ├── show
│   └── schema
│
├── architecture
│   └── diff
│
├── cache
│   ├── status
│   ├── clear
│   └── verify
│
└── doctor
```

Global built-in options:

```text
--help
--version
```

The command hierarchy is intentionally divided according to user tasks:

- Setup and configuration.
- Analysis and enforcement.
- Dependency exploration.
- Dependency management.
- Baseline management.
- Test selection.
- Diagnostics and maintenance.

All commands must be documented through built-in help.

# 4. Global CLI Behaviour

Every command must follow consistent conventions.

## 4.1 Project root

By default, Buttress should identify the project root using the current working directory and the configured project discovery rules.

Allow explicit root selection:

```bash
buttress check --root ./my-project
```

The root must be validated before analysis begins.

## 4.2 Configuration discovery

Support:

```text
buttress.toml
pyproject.toml
```

The default discovery process must be deterministic.

Recommended behaviour:

1. Respect an explicitly supplied `--config`.
2. Otherwise search the selected project root for `buttress.toml`.
3. If that does not exist, search `pyproject.toml` for `[tool.buttress]`.
4. Load additional domain or workspace configuration only when declared or discovered through documented configuration rules.
5. Report ambiguity when multiple independent root configurations exist.

Do not silently combine unrelated configuration files.

Allow one or more explicitly supplied configuration files where the workspace configuration requires it:

```bash
buttress check \
    --config buttress.toml \
    --config packages/payments/buttress.toml
```

Repeated configuration paths must have documented merge rules.

## 4.3 Common options

Commands that perform project analysis should share the following options where relevant.

| Option | Description |
|---|---|
| `--root PATH` | Specify the project root |
| `--config PATH` | Specify one configuration file; repeatable where supported |
| `--workspace NAME` | Restrict analysis to a configured workspace |
| `--profile NAME` | Use a named configuration profile |
| `--verbose` | Display additional execution information |
| `--debug` | Display detailed diagnostics and debugging information |
| `--quiet` | Suppress non-essential output |
| `--no-progress` | Disable progress indicators |
| `--no-cache` | Disable cache usage for this command |
| `--cache-dir PATH` | Use a custom cache directory |
| `--jobs N` | Configure parallel worker count |
| `--timings` | Display execution timings |
| `--format FORMAT` | Select supported output format |
| `--output PATH` | Write output to a file |

Not every command needs every option.

Only expose an option where it has a meaningful and documented effect.

## 4.4 Output formats

Use a consistent set of output formats.

| Format | Purpose |
|---|---|
| `terminal` | Human-readable terminal output |
| `text` | Plain-text output without terminal styling |
| `json` | Structured machine-readable output |
| `sarif` | Static-analysis reporting |
| `dot` | Graphviz dependency graphs |
| `mermaid` | Text-based dependency graphs |

Commands should expose only formats appropriate to their result type.

For example, `check` supports terminal, text, JSON and SARIF, while `graph` supports DOT, Mermaid and JSON.

## 4.5 Colour and terminal compatibility

The CLI should support:

- Automatic colour detection.
- `--color auto`.
- `--color always`.
- `--color never`.
- Terminal hyperlink support.
- Windows-compatible terminal output.
- Proper handling of narrow terminal windows.
- Plain-text fallback for terminals that do not support advanced formatting.

When output is piped or redirected, colour and interactive progress indicators should be disabled automatically unless explicitly requested.

## 4.6 Interactive and non-interactive execution

Interactive functionality may be provided through terminal interfaces.

Examples:

- Initial configuration wizard.
- Module boundary editor.
- Configuration editor.
- Confirmation prompts.

However, every important operation must also support non-interactive usage.

In CI environments:

- Never wait indefinitely for user input.
- Never unexpectedly open an interactive editor.
- Never silently accept destructive changes.
- Require explicit arguments or a non-interactive confirmation flag.

---

# 5. `buttress init` — Project Initialization

**Purpose:** Introduce Buttress into an existing Python project.

This should be the first command recommended to a new user.

## Usage

```bash
buttress init
```

## Expected behaviour

The command should:

1. Identify the repository root.
2. Discover Python project configuration files.
3. Identify possible source roots.
4. Discover Python packages and modules.
5. Detect workspace packages.
6. Identify test directories and generated directories.
7. Identify existing project dependencies.
8. Detect potential namespace packages.
9. Suggest an initial Buttress configuration.
10. Explain the proposed configuration.
11. Ask the user to confirm where it should be written.
12. Validate the generated configuration.

## Interactive workflow

Example:

```text
Buttress — Python Architecture Analysis

Welcome!

Let's configure Buttress for your Python project.

Project detected:
  my-project/

Python files found:
  146

Packages found:
  8

Source roots found:
  2

Test directories:
  tests/

Configuration:
  buttress.toml

? How would you like to configure Buttress?

  > Guided setup
    Generate basic configuration
    Start with an empty configuration
```

The user can then select:

- Source roots.
- Package boundaries.
- Excluded paths.
- Workspace configuration.
- Initial module declarations.
- Architecture policy templates.

## Architecture suggestions

Buttress may suggest possible architectural structures based on discovered packages.

For example:

```text
Detected packages:

  api/
  services/
  repositories/
  database/
  common/

Suggested layer architecture:

  API
   |
  Services
   |
  Repositories
   |
  Database
```

These are suggestions only.

Buttress must never automatically assume that a discovered directory hierarchy represents the intended architecture.

The user must approve generated architectural restrictions.

## Options

| Option | Description |
|---|---|
| `--root PATH` | Initialize another project |
| `--config-path PATH` | Select the output configuration path |
| `--non-interactive` | Generate configuration without interactive prompts |
| `--template NAME` | Generate a configuration using a predefined template |
| `--force` | Replace an existing initialization configuration after confirmation |
| `--yes` | Approve non-destructive prompts in non-interactive workflows |
| `--exclude PATH` | Exclude selected paths |
| `--no-detect` | Skip automatic project discovery where applicable |

## Examples

```bash
buttress init
```

```bash
buttress init --root ./backend
```

```bash
buttress init --non-interactive
```

```bash
buttress init --template layered
```

## Safety

- Never overwrite existing user configuration silently.
- Never automatically approve inferred architecture restrictions.
- Never delete existing files.
- Provide a preview before writing.
- Validate the output after generation.

---

# 6. `buttress configure` — Configuration Editor

**Purpose:** Edit module boundaries, architecture rules and other configuration interactively.

This provides functionality similar to Tach's terminal module editor.

This is a terminal interface, not the Stage 2 frontend.

## Usage

```bash
buttress configure
```

The editor should provide:

- Project directory navigation.
- Package discovery.
- Module selection.
- Source-root selection.
- Utility module designation.
- Unchecked module designation.
- Module visibility configuration.
- Layer assignment.
- Dependency declaration.
- Contract creation.
- Interface configuration.
- Exclusion configuration.

## Navigation

Support predictable keyboard navigation.

Example:

```text
Buttress Configuration Editor

Project: my-project

> api/
  services/
  database/
  common/
  tests/

Selected modules:

  [x] api
  [x] services
  [ ] database
  [ ] common

Source roots:

  [x] src/

Actions:
  Enter     Select module
  Space     Toggle selection
  S         Mark source root
  U         Toggle utility
  Esc       Cancel
  Ctrl + S  Review and save
```

Exact key bindings must be documented and work consistently across supported terminals.

## Saving changes

Before saving:

- Show a configuration diff.
- Validate module paths.
- Detect conflicting declarations.
- Warn about existing restrictions that may be changed.
- Allow the user to cancel.

## Options

```bash
buttress configure --section modules
buttress configure --section contracts
buttress configure --section layers
buttress configure --section interfaces
```

Non-interactive users should edit the TOML file directly or use the programmatic configuration API.

---

# 7. `buttress scan` — Source and Dependency Analysis

**Purpose:** Analyse project source code and build the normalized dependency graph without necessarily evaluating architectural policies.

## Usage

```bash
buttress scan
```

## Responsibilities

- Discover source files.
- Parse Python modules.
- Extract imports.
- Resolve imports.
- Classify dependencies.
- Build or reuse the dependency graph.
- Identify unresolved imports.
- Identify ambiguous module resolutions.
- Identify incomplete analysis.
- Generate graph statistics.

## Default output

```text
Buttress Scan

Project: my-project
Source roots: 2

Discovering Python files...
  1,248 files discovered

Analysing imports...
  1,248 files analysed
  8,642 import statements found

Resolving dependencies...
  7,921 first-party import relationships
  518 external dependencies
  112 standard-library relationships
  91 type-checking relationships

Building dependency graph...
  412 modules
  1,736 dependency edges

Analysis completed successfully.

Time:
  Discovery:       0.4s
  Parsing:         2.1s
  Resolution:      0.8s
  Graph building:  0.5s
```

These values are illustrative only. Real output must use actual analysis results.

## Options

| Option | Description |
|---|---|
| `--scope PATH` | Restrict analysis to selected paths |
| `--module MODULE` | Restrict analysis to selected modules where safe |
| `--full` | Force a complete source scan |
| `--include-external` | Include external packages in graph analysis |
| `--include-tests` | Include configured test sources |
| `--include-type-checking` | Include type-checking imports |
| `--output PATH` | Write analysis output |
| `--format json` | Generate a structured analysis summary |

Important: A partial scan must not be confused with a complete repository-wide graph.

If the user requests a restricted scope, the result must indicate its scope and whether complete transitive dependency information is available.

## Examples

```bash
buttress scan
```

```bash
buttress scan --full
```

```bash
buttress scan --workspace payments
```

```bash
buttress scan --format json --output scan.json
```

A successful scan means that source analysis completed according to the selected scope. It does not mean that the architecture is valid.

---

# 8. `buttress check` — Architecture Enforcement

**Purpose:** Validate the project against configured architectural contracts and policies.

This is the most important everyday command.

## Usage

```bash
buttress check
```

By default, it must run all enabled architecture checks configured for the selected project.

These may include:

- Forbidden imports.
- Protected modules.
- Layers.
- Independence.
- Acyclic siblings.
- Explicit module dependencies.
- Public interfaces.
- Visibility.
- External dependency restrictions.
- Circular dependencies.
- Deprecated dependency warnings.
- Custom contracts.
- Suppression validation.
- Configuration effectiveness checks where enabled.

The exact checks depend on the active configuration.

## Example configuration

```toml
[tool.buttress]

[[tool.buttress.contracts]]
id = "database-isolation"
name = "Database cannot access API"
type = "forbidden"

source_modules = ["app.database"]
forbidden_modules = ["app.api"]


[[tool.buttress.contracts]]
id = "application-layers"
name = "Application layer structure"
type = "layers"

layers = [
    ["app.api"],
    ["app.services"],
    ["app.repositories"],
    ["app.database"]
]
```

## Example successful output

```text
Buttress Architecture Check

Project: my-project

Running configured checks...

  Forbidden contracts              PASSED
  Protected contracts              PASSED
  Layer contracts                  PASSED
  Independence contracts           PASSED
  Circular dependency checks       PASSED
  Module dependency policies       PASSED
  Public interface policies        PASSED
  External dependency policies     PASSED

Summary:

  12 contracts checked
  0 errors
  2 warnings
  0 suppressed violations

Architecture check passed.

Completed in 2.8s
```

## Example failed output

```text
Buttress Architecture Check

Project: my-project

FAILED: 2 architectural violations

[ERROR] database-isolation

  app.database.connection
      imports
  app.api.authentication

  File:
  src/app/database/connection.py:18

  Dependency chain:

  app.database.connection
      -> app.services.accounts
          -> app.api.authentication

  Rule:
  The database layer must not depend on the API layer.

  Guidance:
  Move the required shared functionality into an
  independent service or domain component.


[ERROR] public-authentication-api

  app.orders.checkout
      imports
  app.authentication.internal.tokens

  File:
  src/app/orders/checkout.py:12

  Rule:
  Internal authentication modules are not publicly exposed.

Summary:

  12 contracts checked
  2 errors
  0 warnings

Architecture check failed.
```

Actual dependency chains must come from the analysis engine. The CLI must never invent or simplify a chain in a way that misrepresents the real relationships.

## Options

| Option | Description |
|---|---|
| `--contract ID` | Run only a specified contract; repeatable |
| `--category NAME` | Select an architecture-check category |
| `--workspace NAME` | Check a specific workspace |
| `--changed` | Restrict evaluation to changes where safe |
| `--base REV` | Specify base revision for changed-code analysis |
| `--head REV` | Specify target revision |
| `--fail-on LEVEL` | Determine the severity that fails execution |
| `--show-suppressed` | Include suppressed violations in detailed output |
| `--show-baselined` | Include baseline findings |
| `--no-baseline` | Disable baseline comparison |
| `--strict-analysis` | Fail when important analysis remains incomplete |
| `--format FORMAT` | Select result format |
| `--output PATH` | Save the report |

## Examples

Check the complete project:

```bash
buttress check
```

Check one contract:

```bash
buttress check --contract database-isolation
```

Check multiple contracts:

```bash
buttress check \
    --contract database-isolation \
    --contract application-layers
```

Check one workspace:

```bash
buttress check --workspace payments
```

Check a changed revision range:

```bash
buttress check --changed --base main
```

Generate JSON:

```bash
buttress check --format json --output report.json
```

Generate SARIF:

```bash
buttress check --format sarif --output results.sarif
```

Fail on warnings as well as errors:

```bash
buttress check --fail-on warning
```

Display suppressed findings:

```bash
buttress check --show-suppressed
```

## Important behaviour

- A contract must not silently be skipped because it references a missing module.
- An empty contract configuration must not automatically report success.
- Invalid configuration must stop unsafe analysis.
- Unresolved dependencies must be visible.
- Incomplete graph analysis must be reported.
- Suppressed findings must remain inspectable.
- Baseline findings must not be confused with resolved findings.
- The command must reuse the graph for all configured contracts.

`check` is the primary command that developers should use in pre-commit and CI.

---

# 9. `buttress explain` — Dependency Explanation

**Purpose:** Explain why two modules are related through imports.

This command should make dependency investigation significantly easier.

## Usage

```bash
buttress explain SOURCE_MODULE TARGET_MODULE
```

Example:

```bash
buttress explain app.api app.database
```

## Output

```text
Dependency Explanation

Source:
  app.api

Target:
  app.database

Dependency found.

Dependency chain:

  app.api.routes
      |
  app.services.orders
      |
  app.repositories.orders
      |
  app.database.connection

Import locations:

  routes.py:12
  orders.py:8
  orders.py:4

Chain length:
  3 dependency edges

This is an indirect dependency.
```

## Options

| Option | Description |
|---|---|
| `--direct-only` | Only display direct relationships |
| `--all-paths` | Display all discovered paths, subject to safety limits |
| `--shortest` | Display only the shortest dependency chain |
| `--max-paths N` | Limit the number of returned paths |
| `--max-depth N` | Limit traversal depth |
| `--locations` | Display import source locations |
| `--format FORMAT` | Select output format |

## Other usage

Show dependencies of one module:

```bash
buttress explain app.services.orders --dependencies
```

Show modules depending on one module:

```bash
buttress explain app.database.connection --dependents
```

Display why a particular contract failed:

```bash
buttress explain --finding FND-12345
```

The finding reference must be available from the preceding check result or a saved analysis artifact.

## Safety

For large graphs, avoid enumerating every possible path without bounds.

Provide a useful default limit and allow advanced users to request additional paths.

---

# 10. `buttress report` — Dependency Reports

**Purpose:** Generate detailed dependency and usage reports for modules, packages or files.

This command is inspired by Tach's reporting capabilities.

## Usage

```bash
buttress report app.services.orders
```

## Default report

Include:

- Direct dependencies.
- Transitive dependencies.
- Direct dependents.
- Relevant import locations.
- External dependencies.
- Module classification.
- Workspace membership.

## Options

| Option | Description |
|---|---|
| `--dependencies` | Show dependency relationships |
| `--usages` | Show incoming dependency relationships |
| `--external` | Show external imports |
| `--imports` | Show individual import statements |
| `--direct-only` | Exclude transitive relationships |
| `--depth N` | Restrict traversal depth |
| `--dependency-modules LIST` | Filter dependencies |
| `--usage-modules LIST` | Filter dependents |
| `--include-stdlib` | Include standard-library imports |
| `--include-type-only` | Include type-checking relationships |
| `--raw` | Suppress decorative formatting |
| `--format FORMAT` | Choose output format |

## Examples

```bash
buttress report app.services.orders --dependencies
```

```bash
buttress report app.services.orders --usages
```

```bash
buttress report app.services.orders \
    --dependencies \
    --usages \
    --external
```

```bash
buttress report src/app/services/orders.py \
    --imports \
    --format json
```

The report must distinguish direct dependencies from indirect dependencies.

It must not present every transitive dependency as though the module directly imported it.

---

# 11. `buttress map` — Machine-Readable Dependency Map

**Purpose:** Generate a structured dependency map between files or modules.

This command is intended for developers and external automation tools.

## Usage

```bash
buttress map
```

## Default behaviour

Generate a JSON representation of the project's dependency relationships.

Example:

```bash
buttress map --output dependency-map.json
```

## Options

| Option | Description |
|---|---|
| `--direction dependencies` | Show outgoing dependencies |
| `--direction dependents` | Show incoming dependencies |
| `--closure N` | Include relationships up to depth N |
| `--closure all` | Include full transitive closure |
| `--include-tests` | Include test modules |
| `--include-external` | Include external relationships |
| `--include-type-only` | Include type-only relationships |
| `--output PATH` | Write the dependency map |
| `--format json` | Generate JSON |

## Examples

```bash
buttress map --direction dependencies
```

```bash
buttress map --direction dependents
```

```bash
buttress map --closure all
```

```bash
buttress map \
    --direction dependencies \
    --output dependencies.json
```

## JSON requirements

The output must be:

- Versioned.
- Deterministic.
- Machine-readable.
- Structured by module/file identity.
- Explicit about dependency direction.
- Inclusive of source locations where available.
- Clear about external and unresolved relationships.

The output schema must be documented separately.

---

# 12. `buttress graph` — Graph Export

**Purpose:** Generate textual or machine-readable dependency graph representations.

This is a Stage 1 command.

It does not open a browser or render an interactive visual interface.

## Usage

```bash
buttress graph --format dot
```

## Supported formats

### Graphviz DOT

```bash
buttress graph --format dot --output architecture.dot
```

Useful for generating graph images externally.

### Mermaid

```bash
buttress graph --format mermaid --output architecture.mmd
```

Useful for documentation and Markdown-based architecture diagrams.

### JSON

```bash
buttress graph --format json --output graph.json
```

Useful for integrations and future Stage 2 frontend development.

## Options

| Option | Description |
|---|---|
| `--format FORMAT` | `dot`, `mermaid`, `json` |
| `--output PATH` | Output destination |
| `--workspace NAME` | Select workspace |
| `--include PATH` | Include selected paths |
| `--exclude PATH` | Exclude selected paths |
| `--direction` | Select relationship direction where supported |
| `--max-depth N` | Restrict graph depth |
| `--include-external` | Include third-party dependencies |
| `--include-lazy` | Include lazy imports |
| `--include-type-only` | Include type-only dependencies |
| `--max-nodes N` | Limit graph size |
| `--summary` | Display graph statistics |

If graph output is truncated because of configured limits, the output must explicitly indicate truncation.

## No Stage 1 visual frontend

The graph command must generate files or text only.

It must not start a browser server.

---

# 13. `buttress sync` — Dependency Synchronization

**Purpose:** Compare configured architectural dependencies against actual discovered dependencies.

This command provides Tach-style synchronization.

## Usage

```bash
buttress sync
```

## Default behaviour

Generate a proposed synchronization report without modifying configuration.

Example:

```text
Buttress Dependency Synchronization

Modules analysed: 42

Proposed changes:

  Add dependencies:
    app.services -> app.database
    app.api -> app.services

  Unused declarations:
    app.services -> app.legacy

  Missing modules:
    app.reporting

No configuration changes were made.

Run with --apply to apply approved changes.
```

## Options

| Option | Description |
|---|---|
| `--add-missing` | Propose newly discovered dependency declarations |
| `--remove-unused` | Propose removing stale dependency declarations |
| `--prune-missing-modules` | Remove configuration entries for modules that no longer exist |
| `--workspace NAME` | Restrict synchronization to a workspace |
| `--dry-run` | Display changes without writing |
| `--apply` | Apply the reviewed changes |
| `--output PATH` | Save the proposed diff |
| `--force` | Override specific safety checks with explicit confirmation |

## Examples

Preview synchronization:

```bash
buttress sync
```

Preview additions:

```bash
buttress sync --add-missing
```

Preview additions and stale declarations:

```bash
buttress sync \
    --add-missing \
    --remove-unused
```

Apply approved additions:

```bash
buttress sync --add-missing --apply
```

## Safety requirements

- Preview changes by default.
- Never overwrite unrelated configuration.
- Preserve comments and formatting where possible.
- Validate generated configuration.
- Show a diff before applying.
- Create atomic file updates.
- Detect concurrent configuration modifications.
- Never weaken restrictive architecture rules silently.
- Require explicit options for removing declarations.

Observed dependencies are not necessarily architecturally acceptable dependencies.

Synchronization must not automatically convert every existing import into an approved architectural relationship.

---

# 14. `buttress check-external` — Third-Party Dependency Validation

**Purpose:** Validate imports from external Python packages against declared project dependencies.

## Usage

```bash
buttress check-external
```

## Responsibilities

- Discover external imports.
- Distinguish first-party packages from third-party packages.
- Inspect project dependency declarations.
- Validate package-to-import-name mappings.
- Detect undeclared dependencies.
- Detect potentially unused declarations.
- Inspect optional dependency groups.
- Support workspace-specific dependency declarations.
- Identify namespace packages.
- Report unresolved distribution mappings.

## Example output

```text
External Dependency Check

Package: payments

Declared dependencies:
  requests
  pydantic

Discovered imports:
  requests
  pydantic
  boto3

Undeclared dependencies:

  boto3

  Imported in:
    src/payments/storage.py:7

Result:
  FAILED
```

## Options

```bash
buttress check-external --workspace payments
```

```bash
buttress check-external --format json
```

```bash
buttress check-external --include-optional
```

```bash
buttress check-external --strict
```

The checker must correctly distinguish Python import names from package distribution names.

---

# 15. `buttress baseline` — Existing Violation Management

**Purpose:** Allow gradual adoption of architecture restrictions in existing repositories.

The baseline system is a Buttress enhancement.

## Commands

```bash
buttress baseline create
buttress baseline update
buttress baseline diff
buttress baseline inspect
```

## 15.1 Create

```bash
buttress baseline create
```

Generate a baseline from currently detected findings.

Options:

```bash
buttress baseline create --output .buttress-baseline.json
```

```bash
buttress baseline create --workspace payments
```

The command must show exactly what is being recorded.

## 15.2 Update

```bash
buttress baseline update
```

Refresh an existing baseline using the current analysis.

This operation must require explicit approval because it changes the project's accepted findings.

## 15.3 Diff

```bash
buttress baseline diff
```

Compare current findings with the stored baseline.

Report:

- New violations.
- Existing violations.
- Resolved violations.
- Changed findings.
- Missing baseline entries.
- Invalid or stale baseline records.

## 15.4 Inspect

```bash
buttress baseline inspect
```

Display baseline information and recorded findings.

## Requirements

- Use a version-controlled format.
- Preserve finding identity.
- Avoid line-number-only fingerprints.
- Detect stale entries.
- Support contract-specific filtering.
- Support multiple workspaces.
- Integrate with CI.
- Never hide baseline contents from detailed reports.

---

# 16. `buttress test` — Test Impact Analysis

**Purpose:** Identify which tests may be affected by changed source files.

This functionality is inspired by Tach.

## Default behaviour

```bash
buttress test
```

The command should analyse changes and display potentially affected tests without executing or skipping any tests.

This makes the default operation safe.

## Options

| Option | Description |
|---|---|
| `--base REV` | Base Git revision |
| `--head REV` | Target Git revision |
| `--run` | Execute the selected tests |
| `--all` | Select all tests |
| `--dry-run` | Display selection without execution |
| `--explain` | Explain why each test was selected |
| `--fallback-all` | Select all tests if analysis is incomplete |
| `--pytest-args` | Configure pytest arguments where supported |
| `--workspace NAME` | Restrict to one workspace |

## Examples

Analyse affected tests:

```bash
buttress test --base main
```

Display selection reasons:

```bash
buttress test --base main --explain
```

Actually execute affected tests:

```bash
buttress test --base main --run
```

Run all tests:

```bash
buttress test --all --run
```

## Safety

- Never execute a project test suite without explicit user intent.
- Never skip tests based on incomplete dependency information.
- Default to selecting more tests when uncertainty exists.
- Support dynamic imports and shared fixtures conservatively.
- Display tests excluded from selection and the reason.
- Preserve normal pytest behaviour.

---

# 17. `buttress deadcode` — Unused Code Discovery

**Purpose:** Identify potentially unused modules, functions and classes.

## Usage

```bash
buttress deadcode scan
```

## Output

```text
Potentially Unused Code

Modules:
  app.legacy.exporter
  app.services.old_reports

Potentially unused symbols:
  app.utils.old_formatter

Analysis limitations:
  Dynamic references may not be discoverable statically.

No source files were modified.
```

## Options

```bash
buttress deadcode scan --format json
```

```bash
buttress deadcode scan --workspace payments
```

```bash
buttress deadcode scan --include-symbols
```

Requirements:

- Detect modules without incoming imports.
- Detect potentially unused symbols.
- Recognize configured entry points.
- Exclude intentionally public APIs.
- Account for framework and plugin registration limitations.
- Report confidence and analysis uncertainty.
- Never automatically delete source files.

This command is for discovery only.

---

# 18. `buttress config` — Configuration Utilities

Provide commands for inspecting and validating configuration.

## 18.1 Validate

```bash
buttress config validate
```

Check:

- TOML syntax.
- Configuration schema.
- Contract fields.
- Module paths.
- Layer definitions.
- Duplicate declarations.
- Invalid references.
- Conflicting policies.
- Ignore rules.
- Workspace declarations.

## 18.2 Show

```bash
buttress config show
```

Display normalized effective configuration.

The command should indicate the source of each important setting.

## 18.3 Schema

```bash
buttress config schema
```

Generate or display the JSON Schema associated with the current configuration version.

Example:

```bash
buttress config schema --output buttress.schema.json
```

---

# 19. `buttress architecture diff` — Architecture Drift Analysis

**Purpose:** Compare the architecture of different repository revisions.

## Usage

```bash
buttress architecture diff --base main
```

Compare:

- New imports.
- Removed imports.
- New dependency relationships.
- Removed dependency relationships.
- Newly introduced cycles.
- Changed architectural layers.
- Changed public interfaces.
- New contract violations.
- External dependency changes.

## Options

```bash
buttress architecture diff \
    --base main \
    --head HEAD
```

```bash
buttress architecture diff \
    --base v1.0.0 \
    --head HEAD \
    --format json
```

The comparison must account for changed source roots and module identities.

A renamed file must not automatically be interpreted as an unrelated new module if the rename can be established reliably.

---

# 20. `buttress cache` — Cache Management

Provide dedicated commands for cache inspection and maintenance.

## 20.1 Status

```bash
buttress cache status
```

Display:

- Cache location.
- Cache version.
- Number of entries.
- Cache size.
- Last successful update.
- Cache integrity.
- Available graph snapshots.
- Cache state.

## 20.2 Clear

```bash
buttress cache clear
```

Clear relevant cached analysis.

Allow more targeted operations:

```bash
buttress cache clear --source
buttress cache clear --graph
buttress cache clear --all
```

The command must confirm destructive cache operations when used interactively.

## 20.3 Verify

```bash
buttress cache verify
```

Check:

- Cache integrity.
- Schema version.
- Stored artifacts.
- Checksums.
- Index consistency.
- Recoverability.

Corrupted cache entries must be safely invalidated and rebuilt where possible.

Cache removal must never modify analysed source files.

---

# 21. `buttress doctor` — Environment Diagnostics

**Purpose:** Diagnose installation and environment problems.

## Usage

```bash
buttress doctor
```

## Checks

- Buttress installation.
- Python version.
- Supported Python syntax version.
- Optional dependencies.
- Project discovery.
- Configuration validity.
- Source-root accessibility.
- Cache permissions.
- Cache integrity.
- Git availability.
- Pytest integration availability.
- Package metadata availability.
- Filesystem permissions.
- Workspace resolution.
- Plugin registration.

## Example output

```text
Buttress Environment Diagnostics

Installation                  OK
Python environment            OK
Configuration                 OK
Source roots                  OK
Workspace resolution          OK
Dependency graph backend     OK
Cache access                  OK
Git integration               OK
Pytest integration            AVAILABLE

2 warnings:

1. An optional workspace contains unresolved imports.
2. A configured module is not included in any architecture policy.

Diagnostics completed.
```

Warnings must explain whether they affect analysis completeness or only optional functionality.

---

# 22. Command Option Consistency

All relevant commands must follow a shared argument naming convention.

| Concept | Standard option |
|---|---|
| Project directory | `--root` |
| Configuration | `--config` |
| Workspace | `--workspace` |
| Output format | `--format` |
| Output destination | `--output` |
| Verbosity | `--verbose` |
| Debugging | `--debug` |
| Quiet mode | `--quiet` |
| Progress | `--no-progress` |
| Cache disabling | `--no-cache` |
| Cache location | `--cache-dir` |
| Worker count | `--jobs` |
| Performance details | `--timings` |

Avoid inventing different option names for the same concept in different commands.

Avoid requiring users to remember multiple incompatible spellings.

---

# 23. Exit Code Specification

The CLI must use stable exit codes.

| Exit code | Meaning |
|---:|---|
| `0` | Operation completed successfully; no enforced failure condition |
| `1` | Architectural or dependency violations exceeded the configured failure threshold |
| `2` | Invalid CLI usage or arguments |
| `3` | Configuration error |
| `4` | Analysis incomplete or failed due to an unsupported or unresolved condition requiring termination |
| `5` | Operational error, including filesystem or cache failures that prevent the operation |
| `130` | User interrupted execution |

The distinction between violation failure and analysis failure is important.

A project that contains an actual architectural violation is different from a project that Buttress could not analyse correctly.

The JSON and SARIF outputs must include corresponding status information.

Exit codes must remain stable across minor releases.

---

# 24. CI/CD and Automation Behaviour

The CLI must be suitable for automated execution.

## 24.1 No interactive prompts

When running in CI:

- Never wait for terminal input.
- Never open an interactive configuration editor.
- Never unexpectedly modify configuration.
- Never execute tests unless explicitly requested.
- Never apply dependency synchronization automatically.

## 24.2 Machine-readable output

Provide:

```bash
buttress check --format json
```

```bash
buttress check --format sarif
```

Support output redirection without terminal formatting contaminating the structured output.

## 24.3 GitHub Actions example

```yaml
name: Architecture Check

on:
  pull_request:

jobs:
  buttress:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.x"

      - name: Install Buttress
        run: pip install buttress

      - name: Check Architecture
        run: buttress check

      - name: Generate SARIF
        if: always()
        run: buttress check --format sarif --output buttress-results.sarif
```

This is an illustrative workflow. The final integration should avoid running the complete analysis twice where one analysis result can safely be reused.

The production integration should preferably generate the check result and SARIF artifact from one execution.

## 24.4 Pre-commit example

```yaml
repos:
  - repo: local
    hooks:
      - id: buttress
        name: Buttress Architecture Check
        entry: buttress check
        language: system
        pass_filenames: false
```

Buttress must document the correct installation strategy for the project's environment.

Do not make pre-commit correctness depend on only the files supplied by the hook, because architectural dependencies may involve files that were not modified.

---

# 25. CLI Help System

The help system is part of the product experience.

Every command must have useful, concise and structured help.

## 25.1 Main help

Running:

```bash
buttress --help
```

Should display:

```text
Buttress

Python Architecture Analysis and Enforcement

Usage:
  buttress [OPTIONS] COMMAND

Commands:

  Setup
    init             Initialize Buttress in a project.
    configure        Configure modules and architecture rules.

  Analysis
    scan             Analyse source files and dependencies.
    check            Check architectural rules.
    explain          Explain dependency relationships.

  Reports
    report           Generate dependency reports.
    map              Export dependency maps.
    graph            Export dependency graphs.

  Dependencies
    sync             Synchronize declared dependencies.
    check-external   Validate third-party dependencies.

  Quality
    baseline         Manage existing architectural findings.
    test             Identify tests affected by changes.
    deadcode         Discover potentially unused code.

  Configuration
    config           Inspect and validate configuration.

  Maintenance
    architecture     Compare architecture across revisions.
    cache            Manage analysis cache.
    doctor           Diagnose environment and configuration.

Options:
  --version          Show version.
  --help             Show this message.

Documentation:
  <project documentation URL>
```

## 25.2 Individual command help

Example:

```bash
buttress check --help
```

Must display:

- Command purpose.
- Usage syntax.
- Required arguments.
- Available options.
- Default values.
- Relevant examples.
- Output formats.
- Exit-code behaviour.

## 25.3 Error suggestions

An unknown command should produce a useful suggestion.

Example:

```text
Error: Unknown command 'chek'.

Did you mean:
  check
```

Unknown configuration properties should similarly identify likely spelling mistakes.

## 25.4 First-use guidance

If Buttress is installed but the current project is not configured, commands should explain the next action.

Example:

```text
Buttress configuration was not found.

Run:

  buttress init

to initialize this project.
```

Do not display lengthy setup documentation every time.

---

# 26. Shell Completion

Support command completion for popular shells:

- Bash.
- Zsh.
- Fish.
- PowerShell.

Completion should cover:

- Commands.
- Options.
- Output formats.
- Workspace names where discoverable.
- Configured contract identifiers.
- Relevant module names where practical.

Completion must not require expensive full graph construction on every keystroke.

---

# 27. User Experience and Terminal Output

## 27.1 General presentation

The output must be:

- Clean.
- Structured.
- Easy to read.
- Consistent.
- Useful on narrow terminals.
- Appropriate for both small and large repositories.

Use restrained colour and symbols.

Do not overload terminal output with decorative banners or excessive animations.

## 27.2 Progress reporting

For large operations, display meaningful progress.

Example:

```text
Discovering source files       [completed]
Analysing Python imports       [running]
Resolving dependencies        [pending]
Building dependency graph      [pending]
Evaluating contracts           [pending]
Generating report              [pending]
```

Progress reporting should be phase-based when exact percentages are unavailable.

Do not show fabricated progress percentages.

## 27.3 Large-repository output

Avoid printing thousands of individual findings by default.

Provide:

- Summary.
- Most relevant violations.
- Grouped findings.
- Counts.
- Affected modules.
- Paths to complete reports.
- Options for detailed output.

For example:

```text
Found 284 violations.

Displaying the first 10.

Use:
  buttress check --verbose

or:
  buttress check --format json --output report.json

to inspect all results.
```

## 27.4 Terminal links

Where supported, file paths should be clickable.

Provide file paths and line numbers even when hyperlinks are unavailable.

---

# 28. Command Aliases and Compatibility

Buttress should have a small number of convenient aliases.

Potential aliases:

| Canonical command | Alias |
|---|---|
| `check` | `lint` |
| `check-external` | `external check` |
| `graph` | None initially |

Aliases must behave identically to canonical commands.

Avoid creating several alternative names for the same functionality.

Buttress is not required to replicate competitor command names exactly.

The goal is familiarity without unnecessary CLI complexity.

Future compatibility aliases must be documented and deprecated through a clear policy.

---

# 29. Command Behaviour Matrix

This matrix defines the expected behaviour of the complete Stage 1 CLI.

| Command | Reads source | Checks architecture | Writes project files | Primary output |
|---|---|---|---|---|
| `init` | Yes | Optional discovery | Yes, after approval | Configuration |
| `configure` | Yes | Optional validation | Yes, after approval | Configuration |
| `scan` | Yes | No | Cache only | Scan summary |
| `check` | Yes | Yes | Cache only | Findings |
| `explain` | Graph data | No | No | Dependency explanation |
| `report` | Graph data | No | Optional report file | Dependency report |
| `map` | Graph data | No | Optional map file | JSON map |
| `graph` | Graph data | No | Optional graph file | DOT/Mermaid/JSON |
| `sync` | Yes | Dependency comparison | Only with `--apply` | Configuration diff |
| `check-external` | Yes | External dependency validation | Cache only | External report |
| `baseline create` | Analysis results | Baseline generation | Yes | Baseline |
| `baseline update` | Analysis results | Baseline comparison | Yes | Updated baseline |
| `baseline diff` | Analysis results | Baseline comparison | No | Baseline differences |
| `baseline inspect` | Baseline data | No | No | Baseline report |
| `test` | Graph and Git data | Impact analysis | Only test execution if requested | Test selection/report |
| `deadcode scan` | Yes | Unused-code analysis | Cache only | Candidate report |
| `config validate` | Configuration | Validation | No | Validation result |
| `config show` | Configuration | No | No | Normalized configuration |
| `config schema` | Schema model | No | Optional schema file | JSON Schema |
| `architecture diff` | Two graph snapshots | Architecture comparison | Optional report | Drift report |
| `cache status` | Cache metadata | No | No | Cache information |
| `cache clear` | Cache metadata | No | Deletes cache | Maintenance result |
| `cache verify` | Cache data | Integrity checks | Cache repair where explicitly supported | Integrity report |
| `doctor` | Environment and config | Diagnostics | No | Diagnostic report |

All project modifications must be clearly identifiable.

Cache files must remain separate from project source and architecture configuration.

---

# 30. Mandatory CLI Quality Requirements

Every CLI command must satisfy the following applicable requirements before being considered complete.

## Correctness

- Correctly parse user arguments.
- Validate all command options.
- Use the shared application layer.
- Produce accurate results.
- Handle incomplete analysis.
- Return correct exit codes.

## Usability

- Provide useful help.
- Show understandable errors.
- Support examples.
- Avoid unnecessary prompts.
- Make destructive operations explicit.
- Display meaningful progress.

## Automation

- Support non-interactive operation.
- Produce structured output.
- Maintain stable exit codes.
- Avoid terminal formatting in machine-readable output.
- Work in CI environments.

## Performance

- Reuse graph snapshots where safe.
- Respect cache settings.
- Avoid repeated expensive scans.
- Support selected scopes and workspaces.
- Handle large outputs efficiently.

## Maintainability

- Keep CLI code separate from business logic.
- Use shared argument conventions.
- Reuse application services.
- Test commands independently.
- Preserve a stable command API where possible.

## Testing

Every command must have:

- Successful execution tests.
- Invalid argument tests.
- Configuration failure tests where relevant.
- Output format tests.
- Exit-code tests.
- Non-interactive tests.
- Large-project tests where applicable.

---

# 31. CLI Acceptance Criteria

The Stage 1 CLI is complete only when:

1. A developer can initialize a Python project without manually creating every configuration section.
2. A developer can perform a complete architecture check with one command.
3. A developer can run individual contracts.
4. A developer can understand dependency paths behind violations.
5. A developer can inspect dependencies and dependents.
6. A developer can export dependency maps and graphs.
7. A developer can synchronize configuration safely.
8. A developer can validate third-party dependency declarations.
9. A developer can create and manage architectural baselines.
10. A developer can identify affected tests.
11. A developer can inspect potentially unused code.
12. A developer can validate configuration independently.
13. A developer can compare architecture across Git revisions.
14. A developer can inspect and maintain the cache.
15. A developer can diagnose environment problems.
16. All commands work without a frontend.
17. All important functionality is also accessible through the documented Python API.
18. All commands work correctly in large repositories.
19. Structured output is stable and usable.
20. CLI failures distinguish actual violations from analysis and configuration errors.

---

# 33. `buttress fix` — Architecture Auto-Remediation & Repair

**Purpose:** Preview, apply, and safely rollback automated architectural repairs for contract violations.

The command operates with explicit user approval, atomic transactions, automatic backup, and post-fix AST and contract verification.

## Usage

```bash
# List all active violations with fixability classification
buttress fix --list

# Preview unified diffs for fixable violations without modifying files
buttress fix --preview

# Interactively review and apply eligible repairs
buttress fix --apply

# Apply all non-conflicting, automatically fixable repairs in selected scope
buttress fix --all --yes

# View audit history of past remediation transactions
buttress fix --history

# Safely undo/rollback a specific transaction
buttress fix --undo <tx_id>
```

## Options

| Option | Description |
|---|---|
| `--list` | List all active violations with their fixability classification. |
| `--preview` | Preview proposed source modifications and unified diffs without modifying files. |
| `--apply` | Apply approved remediation modifications to source files (prompts unless `-y`). |
| `--all` | Target all non-conflicting automatically fixable violations across selected scope. |
| `--scope [project\|file\|contract]` | Scope filter for remediation planning (defaults to `project`). |
| `--file PATH` | Restrict remediation to violations within a specific source file. |
| `--contract NAME` | Restrict remediation to violations of a specific contract name. |
| `--rule ID` | Restrict remediation to a specific remediation rule ID. |
| `-y, --yes` | Non-interactive mode; bypass interactive approval prompt. |
| `--history` | Display audit history of previously applied remediation transactions. |
| `--undo TX_ID` | Rollback an applied remediation transaction by transaction ID. |

---

# 34. Final CLI Design Principle

Buttress must not make developers learn the entire internal architecture just to use the product.

A new user should be able to start with:

```bash
pip install buttress

buttress init

buttress check
```

An experienced developer should be able to perform more advanced operations:

```bash
buttress scan --full --timings

buttress check \
    --workspace payments \
    --format sarif \
    --output results.sarif

buttress explain \
    app.api \
    app.database

buttress architecture diff --base main

buttress test --base main --run
```

An enterprise team should be able to integrate Buttress into its development and CI workflows without requiring a hosted service or frontend.

**The CLI must make everyday operations simple without restricting advanced functionality. It should be approachable for beginners and dependable for professional engineering teams.**