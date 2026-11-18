# BUTTRESS — COMPLETE ARCHITECTURE ANALYSIS, ENFORCEMENT & REMEDIATION REFERENCE

> **Comprehensive Technical Reference, Operations Manual, API Specification, and Developer Guide**  
> *Version:* `0.2.0a1`  
> *Platform:* Python 3.10+ (Verified on Python 3.14.6)  
> *Repository:* [https://github.com/v3ravani/buttress](https://github.com/v3ravani/buttress)  
> *Distribution:* PyPI (`buttress`), CLI (`buttress`), Python SDK (`buttress.api`), Web UI (Desktop Visual Platform)

---

## TABLE OF CONTENTS

1. [Project Overview](#1-project-overview)
   - [What is Buttress?](#what-is-buttress)
   - [Problems Solved & Competitive Parity](#problems-solved--competitive-parity)
   - [Architecture & Technology Stack](#architecture--technology-stack)
   - [Repository Folder Structure](#repository-folder-structure)
   - [Installation & Prerequisites](#installation--prerequisites)
   - [Local Server & Web UI Startup](#local-server--web-ui-startup)
2. [Complete Feature Reference](#2-complete-feature-reference)
   - [Static Analysis Engine](#static-analysis-engine)
   - [Dependency Graph Engine](#dependency-graph-engine)
   - [Architectural Contract Enforcement](#architectural-contract-enforcement)
   - [Baseline Management & Drift Suppression](#baseline-management--drift-suppression)
   - [One-Click Architecture Auto-Remediation Engine](#one-click-architecture-auto-remediation-engine)
   - [External Dependency & Manifest Validation](#external-dependency--manifest-validation)
   - [VCS-Aware Test Impact Analysis](#vcs-aware-test-impact-analysis)
   - [Dead Code & Unused Module Detection](#dead-code--unused-module-detection)
   - [Module Policy Synchronization](#module-policy-synchronization)
   - [Multi-Format Compliance Reporting](#multi-format-compliance-reporting)
3. [Complete CLI Reference](#3-complete-cli-reference)
   - [Global Options & Syntax](#global-options--syntax)
   - [Exit Code Standards](#exit-code-standards)
   - [Exhaustive Subcommand Reference](#exhaustive-subcommand-reference)
4. [Architectural Contracts Reference](#4-architectural-contracts-reference)
   - [Built-in Contract Evaluators (7 Core Types)](#built-in-contract-evaluators-7-core-types)
   - [Configuration Schema & Parameter Validation](#configuration-schema--parameter-validation)
   - [Complete `buttress.toml` Configuration Examples](#complete-buttress-toml-configuration-examples)
5. [Custom Contract System — Detailed Guide](#5-custom-contract-system--detailed-guide)
   - [Generic Declarative Contract Builder (No Python Required)](#generic-declarative-contract-builder-no-python-required)
   - [The 6 Declarative Rule Capabilities](#the-6-declarative-rule-capabilities)
   - [Python-Based Custom Contract Plugins](#python-based-custom-contract-plugins)
   - [Plugin Discovery, Lifecycle & Registration](#plugin-discovery-lifecycle--registration)
   - [Step-by-Step Tutorial: Authoring a Custom Contract Plugin](#step-by-step-tutorial-authoring-a-custom-contract-plugin)
6. [Custom Remediation Plugin Architecture — Detailed Guide](#6-custom-remediation-plugin-architecture--detailed-guide)
   - [Architecture & Mechanics of Custom Remediation](#architecture--mechanics-of-custom-remediation)
   - [The `CustomRemediationRule` Interface](#the-customremediationrule-interface)
   - [Connecting Contract Violations to Remediation Rules](#connecting-contract-violations-to-remediation-rules)
   - [Fixability & Safety Classifications](#fixability--safety-classifications)
   - [AST/CST Transformations & Unified Diff Generation](#astcst-transformations--unified-diff-generation)
   - [Approval, Atomic Writes, Backups, and Undo Rollback](#approval-atomic-writes-backups-and-undo-rollback)
   - [Conflict Detection & Post-Fix Rescan Verification](#conflict-detection--post-fix-rescan-verification)
   - [Complete Paired Contract & Remediation Plugin Tutorial](#complete-paired-contract--remediation-plugin-tutorial)
7. [Built-in Auto-Remediation — Detailed Guide](#7-built-in-auto-remediation--detailed-guide)
   - [The 6 Standard Remediation Rules](#the-6-standard-remediation-rules)
   - [CLI, UI, API, and SDK Workflows](#cli-ui-api-and-sdk-workflows)
   - [Safety Limits: When Auto-Fix Must Not Be Attempted](#safety-limits-when-auto-fix-must-not-be-attempted)
8. [REST API Reference](#8-rest-api-reference)
   - [Server Configuration & Authentication](#server-configuration--authentication)
   - [Exhaustive Endpoint Catalog & Payloads](#exhaustive-endpoint-catalog--payloads)
   - [Executable `curl` Command Examples](#executable-curl-command-examples)
9. [Python SDK Reference](#9-python-sdk-reference)
   - [Core SDK Architecture & Imports](#core-sdk-architecture--imports)
   - [The `Project` Class](#the-project-class)
   - [Programmatic Contracts, Remediation & Transactions](#programmatic-contracts-remediation--transactions)
   - [Executable Python Scripts](#executable-python-scripts)
10. [Web UI Guide](#10-web-ui-guide)
    - [Desktop Visual Platform Architecture](#desktop-visual-platform-architecture)
    - [11 Specialized Interactive Views](#11-specialized-interactive-views)
    - [Interactive Remediation Console & Contract Studio](#interactive-remediation-console--contract-studio)
11. [Practical End-to-End Tutorials](#11-practical-end-to-end-tutorials)
    - [Tutorial 1: Installing and Initializing a Clean Project](#tutorial-1-installing-and-initializing-a-clean-project)
    - [Tutorial 2: Enforcing Layered Architecture in a Monorepo](#tutorial-2-enforcing-layered-architecture-in-a-monorepo)
    - [Tutorial 3: Defining a Declarative Custom Contract via Web UI](#tutorial-3-defining-a-declarative-custom-contract-via-web-ui)
    - [Tutorial 4: Developing a Standalone Python Contract Plugin](#tutorial-4-developing-a-standalone-python-contract-plugin)
    - [Tutorial 5: Implementing an AST-Driven Custom Remediation Plugin](#tutorial-5-implementing-an-ast-driven-custom-remediation-plugin)
    - [Tutorial 6: Pair Workflow: Contract $\rightarrow$ Violation $\rightarrow$ Auto-Fix $\rightarrow$ Rollback](#tutorial-6-pair-workflow-contract-violation-auto-fix-rollback)
    - [Tutorial 7: Managing Baseline Technical Debt During Migrations](#tutorial-7-managing-baseline-technical-debt-during-migrations)
    - [Tutorial 8: Automated CI Quality Gate with Exit Code Handling](#tutorial-8-automated-ci-quality-gate-with-exit-code-handling)
    - [Tutorial 9: Programmatic Automation with Python SDK](#tutorial-9-programmatic-automation-with-python-sdk)
    - [Tutorial 10: Headless REST API Integration with Remote Dashboards](#tutorial-10-headless-rest-api-integration-with-remote-dashboards)
12. [Troubleshooting & Limitations](#12-troubleshooting--limitations)
    - [Diagnostic Guide & `buttress doctor`](#diagnostic-guide--buttress-doctor)
    - [Common Errors & Resolutions](#common-errors--resolutions)
    - [Architectural Boundaries & Unsupported Capabilities](#architectural-boundaries--unsupported-capabilities)

---

## 1. PROJECT OVERVIEW

### What is Buttress?
**Buttress** is an enterprise-grade static architecture analysis, contract enforcement, and automated remediation engine for Python codebases. It enables software architects, engineering leads, and platform teams to mathematically model, continuously verify, and automatically repair software boundaries, dependency directions, module policies, and architectural standards across monolithic codebases, modular packages, and enterprise monorepos.

### Problems Solved & Competitive Parity
In large Python systems, architectural erosion is inevitable: domain boundaries dissolve, circular dependencies stall build and test systems, Presentation layers query database clients directly, and deprecated private modules leak across team boundaries.

Buttress unifies and expands upon the capabilities of existing Python tools:
- **Full Import Linter Parity:** Supports all contract models (Layers, Forbidden, Independence) with cycle-breaking, shortest-path calculation, ignore rules, and multi-package roots.
- **Full Tach Parity:** Supports module policies (`depends_on` allowlists, `cannot_depend_on` denylists), visibility barriers, domain boundaries, external dependency tracking, interface symbol checking, and lockfile synchronization.
- **Buttress Innovation (One-Click Auto-Remediation):** Unlike tools that merely report failures and exit non-zero, Buttress features an AST/CST-powered remediation engine that safely previews unified diffs, applies atomic file modifications, maintains backup snapshots, executes post-fix verification rescans, and supports single-command rollbacks.
- **Custom Extensibility:** Dual-mode extensibility providing a **Generic Declarative Custom Contract Builder** (defining custom rules without writing Python) and a **Custom Remediation Plugin Architecture** (authoring Python-based domain transformers).

### Architecture & Technology Stack
Buttress follows a strict 7-layer decoupled architecture:
1. **Layer 1: Interfaces & Presentation:** CLI (`click`, `rich`), Desktop Visual Platform (`http.server` backend, vanilla ES6/CSS3 single-page web app).
2. **Layer 2: Application Services:** `AnalysisService`, `ContractService`, `BaselineService`, `RemediationService`, `SyncService`.
3. **Layer 3: Domain Models:** `DependencyGraph`, `Module`, `ImportStatement`, `Finding`, `ContractResult`, `RemediationProposal`.
4. **Layer 4: Analysis Engine:** AST parsing (`ast`), CST transformation (`libcst`), Graph analysis (`networkx`), import discovery.
5. **Layer 5: Contracts Engine:** `BaseContract`, `ContractRegistry`, 7 built-in evaluators, and `DeclarativeContract`.
6. **Layer 6: Auto-Remediation Engine:** `BaseRemediationRule`, `CustomRemediationRule`, `RemediationRuleRegistry`, `DiffGenerator`, `TransactionManager`, `PostFixVerifier`.
7. **Layer 7: Infrastructure & Storage:** Configuration loading (`tomllib`, `pydantic`), SQLite / JSON caching, disk backup transactions.

### Repository Folder Structure
```text
buttress/
├── pyproject.toml              # Build specifications, dependencies, entrypoints
├── buttress.toml               # Project configuration, contracts, policies, plugins
├── src/
│   └── buttress/
│       ├── analysis/           # Import discovery, AST parser, caching, graph builder
│       ├── api/                # Public Python SDK entrypoints (Project, check_project)
│       ├── application/        # Application service coordinators
│       ├── cli/                # Click CLI commands and formatters
│       │   └── commands/       # Subcommands (check, fix, show, contracts, etc.)
│       ├── configuration/      # Pydantic models, discovery, loader
│       ├── contracts/          # Base contract class, registry, built-in evaluators
│       │   ├── builtins/       # forbidden, layers, independence, protected, etc.
│       │   └── declarative.py  # Generic Custom Contract Builder
│       ├── domain/             # Graph, Finding, Module, ImportSite, Policy
│       ├── plugins/            # PluginLoader, PluginManager, discovery hooks
│       ├── remediation/        # Auto-remediation engine, diffs, transactions
│       │   ├── rules/          # Built-in and Custom remediation rules
│       │   ├── conflicts.py    # Multi-proposal line-overlap conflict detector
│       │   ├── diff.py         # Unified diff generator and line stats
│       │   ├── service.py      # RemediationService application facade
│       │   ├── transaction.py  # Atomic file modifications, SHA-256 checks, rollback
│       │   └── verifier.py     # Post-fix rescan and verification
│       └── server/             # Visual Platform HTTP server and REST API
│           ├── api/            # REST API endpoint handlers
│           └── static/         # Zero-dependency ES6 visual web platform
├── tests/
│   ├── unit/                   # 478 unit & integration test suites
│   └── e2e/                    # Playwright browser E2E test suites
└── docs/                       # Architecture diagrams and specifications
```

### Installation & Prerequisites
- **Python Version:** Python 3.10, 3.11, 3.12, 3.13, or 3.14 (fully verified on Python 3.14.6).
- **Virtual Environment:** Recommended to prevent system package pollution.

```bash
# Clone the repository
git clone https://github.com/v3ravani/buttress.git
cd buttress

# Create and activate a virtual environment
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

# Install in editable mode with development dependencies
pip install -e ".[dev]"
```

Verify installation:
```bash
buttress --version
# Output: buttress version 0.2.0a1
```

### Local Server & Web UI Startup
Buttress includes a zero-dependency desktop web application offering interactive architecture visualization, contract creation, and remediation preview.

```bash
# Launch server and automatically open browser
buttress show

# Launch on custom port without opening default browser
buttress show --port 9000 --no-browser
```
The visual platform will be available at `http://127.0.0.1:8765`.

---

## 2. COMPLETE FEATURE REFERENCE

### Static Analysis Engine
- **What it does:** Recursively traverses Python source trees, discovers module boundaries, parses Python syntax into Abstract Syntax Trees (AST), resolves relative and absolute imports according to Python's official import resolution protocol, and extracts detailed source coordinates (`file_path`, `line`, `column`).
- **Internal Mechanics:** Operates via `buttress.analysis.scanner.ProjectScanner` and `buttress.analysis.visitor.ImportVisitor`. Captures standard imports (`import x`), from-imports (`from x import y`), dynamic imports inside functions, `sys.modules` manipulations, and type-checking guards (`if TYPE_CHECKING:`).
- **How to Access:**
  - CLI: `buttress scan`
  - SDK: `buttress.api.scan_project(root)`
  - REST: `POST /api/v1/scan`

### Dependency Graph Engine
- **What it does:** Constructs a high-performance directed multigraph of all module dependencies. Computes transitive closures, detects cycles, calculates efferent (outbound) and afferent (inbound) coupling metrics, and locates the shortest import chains between any two modules.
- **Internal Mechanics:** Implemented in `buttress.domain.graph.DependencyGraph` backed by `networkx.DiGraph`. Edges store metadata containing every physical `ImportSite`.
- **How to Access:**
  - CLI: `buttress graph --cycles`, `buttress graph --dot`, `buttress graph --matrix`
  - SDK: `project.graph.find_cycles()`, `project.graph.shortest_path(source, target)`
  - REST: `GET /api/v1/graph`, `GET /api/v1/cycles`

### Architectural Contract Enforcement
- **What it does:** Evaluates architectural policies against the dependency graph, asserting that code strictly follows declared layering, boundary, or isolation rules.
- **Internal Mechanics:** `ContractRegistry` instantiates evaluators declared in `buttress.toml`. Each contract's `evaluate(graph)` returns a `ContractResult` containing an array of deterministic `Finding` instances with stable fingerprints.
- **How to Access:**
  - CLI: `buttress check`, `buttress check --strict`
  - SDK: `project.check()`
  - REST: `POST /api/v1/check`

### Baseline Management & Drift Suppression
- **What it does:** Allows teams adopting Buttress on legacy codebases to freeze existing violations into a baseline file (`.buttress/baseline.json`), ensuring CI passes on legacy code while strictly blocking any *new* architectural violations.
- **Internal Mechanics:** Uses deterministic SHA-256 fingerprinting based on contract type, rule name, source module, target module, and relative file path (`compute_finding_fingerprint`).
- **How to Access:**
  - CLI: `buttress baseline update`, `buttress baseline diff`, `buttress baseline show`
  - SDK: `buttress.api.generate_baseline(findings)`
  - REST: `GET /api/v1/baseline`, `POST /api/v1/baseline`, `GET /api/v1/baseline/diff`

### One-Click Architecture Auto-Remediation Engine
- **What it does:** Automatically repairs architectural violations by generating precise LibCST/AST source modifications, displaying unified diffs, requesting confirmation, atomically applying changes with backups, and verifying results.
- **Internal Mechanics:** Managed by `RemediationService`. Matches violations against built-in rules or custom plugin rules. Computes `RemediationProposal` with full unified diff. `TransactionManager` executes atomic write operations with pre-change backup snapshots in `.buttress/backups/<tx_id>`.
- **How to Access:**
  - CLI: `buttress fix --list`, `buttress fix --preview --all`, `buttress fix --apply --all`, `buttress fix --undo <tx_id>`
  - UI: Remediation View (`#view-remediation`)
  - REST: `GET /api/v1/remediations/plan`, `POST /api/v1/remediations/apply`, `POST /api/v1/remediations/undo`

### External Dependency & Manifest Validation
- **What it does:** Audits external third-party imports (e.g. `requests`, `numpy`, `pydantic`) against project package manifests (`pyproject.toml`, `requirements.txt`, `setup.cfg`), flagging unpinned, undeclared, or missing dependencies.
- **How to Access:**
  - CLI: `buttress check-external`
  - SDK: `buttress.api.check_external_dependencies(project)`

### VCS-Aware Test Impact Analysis
- **What it does:** Analyzes Git diffs (`git status` or `git diff`) and maps modified files upstream through the dependency graph to determine the minimum subset of test files that must be executed.
- **How to Access:**
  - CLI: `buttress test --affected`
  - REST: `GET /api/v1/test-impact`

### Dead Code & Unused Module Detection
- **What it does:** Detects isolated graph nodes, unimported modules, and stale architecture rules that target modules no longer existing on disk.
- **How to Access:**
  - CLI: `buttress deadcode check`, `buttress deadcode prune`

### Module Policy Synchronization
- **What it does:** Automatically synchronizes explicit module policy headers (`__module_policy__`) and `buttress.toml` files, ensuring declared policies match real code structure.
- **How to Access:**
  - CLI: `buttress sync --check`, `buttress sync --apply`
  - REST: `GET /api/v1/sync/preview`, `POST /api/v1/sync/apply`

### Multi-Format Compliance Reporting
- **What it does:** Exports comprehensive compliance reports in Terminal Text, JSON, Markdown, or HTML formats.
- **How to Access:**
  - CLI: `buttress report --format json --output report.json`
  - REST: `GET /api/v1/reports/export?format=markdown`

---

## 3. COMPLETE CLI REFERENCE

### Global Options & Syntax
Every Buttress CLI invocation follows this canonical syntax:
```bash
buttress [GLOBAL_OPTIONS] <COMMAND> [SUBCOMMAND] [COMMAND_OPTIONS]
```
Global options may appear before or after subcommands:
- `-c, --config PATH`: Explicit path to `buttress.toml` or `pyproject.toml`.
- `-r, --root DIRECTORY`: Project root directory (defaults to current directory `.`).
- `-v, --verbose`: Enable diagnostic logging and full stack traces.
- `-q, --quiet`: Suppress decorative banners; output only actionable errors.
- `--no-cache`: Bypass disk cache and force full project re-scan.
- `--cache-dir PATH`: Override cache location (defaults to `.buttress/cache`).
- `-h, --help`: Display contextual help information.
- `--version`: Display Buttress version.

### Exit Code Standards
The CLI returns standardized Unix exit codes for robust CI/CD integration:
- `0`: **SUCCESS** — Clean architecture; all contracts passed, or command completed cleanly.
- `1`: **CONTRACT VIOLATION** — Architectural contracts failed or unresolved drift detected.
- `2`: **CLI USAGE ERROR** — Invalid flags, missing required arguments, or syntax error.
- `3`: **CONFIGURATION ERROR** — Malformed `buttress.toml`, invalid TOML, or invalid rule parameters.
- `4`: **ANALYSIS ERROR** — Unparseable Python file, broken imports, or graph generation failure.
- `5`: **OPERATIONAL ERROR** — Internal crash, file system permission failure, or unexpected exception.
- `130`: **USER INTERRUPTED** — Keyboard interrupt (`Ctrl+C`).

### Exhaustive Subcommand Reference

#### 1. `buttress init`
Initializes a new Buttress configuration by scanning existing project structure.
```bash
# Interactive configuration generation
buttress init

# Headless initialization with automatic preset detection
buttress init --preset layered --force
```
- `--preset [layered|modular|package|minimal]`: Pre-configure standard contract templates.
- `-f, --force`: Overwrite existing `buttress.toml`.

#### 2. `buttress check`
Evaluates all declared contracts and module policies against the codebase.
```bash
# Standard evaluation
buttress check

# Strict mode: fail on warnings as well as errors
buttress check --strict

# Filter check by specific contract name
buttress check --contract ServiceLayerBoundary

# Output results as structured JSON
buttress check --json
```

#### 3. `buttress fix` (Auto-Remediation)
Previews, applies, or rolls back architectural remediations.
```bash
# 1. List all active violations with fixability classification
buttress fix --list

# 2. Preview unified diffs for all fixable violations across the project
buttress fix --preview --all

# 3. Preview fix for a specific file
buttress fix --preview --file src/app/controllers.py

# 4. Apply all approved non-conflicting fixes with interactive confirmation
buttress fix --apply --all

# 5. Apply fixes in non-interactive mode (CI / headless scripts)
buttress fix --apply --all --yes

# 6. View transaction history
buttress fix --history

# 7. Rollback a previously applied transaction
buttress fix --undo tx_1731945600_a1b2c3d4
```

#### 4. `buttress show` (Web UI Platform)
Launches the desktop visual platform in your default browser.
```bash
# Launch on default port 8765
buttress show

# Launch on custom port without browser popup
buttress show -p 9000 --no-browser
```

#### 5. `buttress contracts`
Inspects registered contract evaluators and custom plugins.
```bash
# List all registered contract evaluators in a formatted table
buttress contracts list

# Filter only built-in contracts
buttress contracts list --builtin-only

# Filter only custom plugin contracts
buttress contracts list --plugins-only

# Export contract metadata as JSON schema
buttress contracts list --json
```

#### 6. `buttress baseline`
Manages baseline technical debt snapshots.
```bash
# Record all current violations into .buttress/baseline.json
buttress baseline update

# Display diff between current violations and baseline
buttress baseline diff

# Inspect baseline statistics
buttress baseline show
```

#### 7. `buttress graph`
Inspects and exports the dependency graph.
```bash
# Display cycle analysis in terminal
buttress graph --cycles

# Export graph as Graphviz DOT format
buttress graph --dot > architecture.dot

# Display coupling matrix for a package
buttress graph --matrix --package app.domain
```

#### 8. `buttress doctor`
Executes an end-to-end environment and health diagnostic check.
```bash
buttress doctor
```
Checks: Python version, AST parsing capability, config validity, cache health, plugin loadability, and git status.

---

## 4. ARCHITECTURAL CONTRACTS REFERENCE

### Built-in Contract Evaluators (7 Core Types)

| Contract Type | Evaluator Class | Purpose | Primary Parameters |
| :--- | :--- | :--- | :--- |
| `forbidden` | `ForbiddenContract` | Prohibits direct or indirect dependencies from source modules to target modules. | `source_modules`, `forbidden_modules`, `allow_indirect`, `exceptions` |
| `layers` | `LayersContract` | Enforces strict top-down hierarchical flow across ordered architectural layers. | `layers`, `exhaustive`, `closed`, `containers` |
| `independence` | `IndependenceContract` | Enforces complete mutual isolation between a set of peer modules or domains. | `modules`, `as_packages`, `exceptions` |
| `protected` | `ProtectedContract` | Restricts access to internal packages, allowing only declared authorized callers. | `package`, `allowed_clients`, `exceptions` |
| `acyclic_siblings` | `AcyclicSiblingsContract` | Prohibits circular dependencies among sibling subpackages under a common root. | `parent_package`, `as_packages` |
| `module_policy` | `ModulePolicyContract` | Enforces explicit module boundaries, dependencies allowlists, and visibility. | `module`, `depends_on`, `cannot_depend_on`, `visibility` |
| `public_interface` | `PublicInterfaceContract` | Restricts external imports to symbols declared in `__all__` or public facades. | `package`, `strict`, `expose_submodules` |

### Configuration Schema & Parameter Validation
All contracts are declared in `buttress.toml` under the `[[contracts]]` array. Every contract requires:
- `name` *(string, unique)*: Identifier for the rule.
- `type` *(string)*: One of the 7 built-ins, `"custom"`, or a registered plugin type.
- `severity` *(string, optional, default: `"error"`)*: `"error"` or `"warning"`.
- `description` *(string, optional)*: Architectural rationale for team reference.

### Complete `buttress.toml` Configuration Examples

```toml
[project]
name = "enterprise_ecommerce"
version = "2.4.0"
root_packages = ["app", "services", "common"]

[analysis]
follow_imports = true
respect_type_checking = true
cache = true

# 1. Layered Architecture Contract
[[contracts]]
name = "StandardFourLayerStack"
type = "layers"
severity = "error"
description = "Enforces unidirectional downward flow from Presentation to Data."
layers = [
    "app.presentation",
    "app.domain",
    "app.services",
    "app.data"
]
containers = ["app"]
closed = true
exhaustive = true

# 2. Forbidden Dependency Contract
[[contracts]]
name = "NoDirectDataFromApi"
type = "forbidden"
severity = "error"
description = "API layer must never import database client directly."
source_modules = ["app.presentation.*"]
forbidden_modules = ["app.data.db_client", "app.data.raw_sql"]
allow_indirect = false
exceptions = [
    "app.presentation.health -> app.data.db_client"
]

# 3. Independence Contract
[[contracts]]
name = "DomainBoundedContextIsolation"
type = "independence"
severity = "error"
description = "Domain modules must remain completely isolated from each other."
modules = [
    "app.domain.billing",
    "app.domain.orders",
    "app.domain.inventory",
    "app.domain.users"
]
as_packages = true

# 4. Protected Subpackage Contract
[[contracts]]
name = "AuthCryptoInternalProtection"
type = "protected"
severity = "error"
description = "Low-level cryptographic signing keys only accessible by auth service."
package = "common.crypto.internal"
allowed_clients = [
    "services.auth.*"
]

# 5. Acyclic Siblings Contract
[[contracts]]
name = "PreventServiceCircularLoops"
type = "acyclic_siblings"
severity = "error"
parent_package = "services"
as_packages = true
```

---

## 5. CUSTOM CONTRACT SYSTEM — DETAILED GUIDE

### Generic Declarative Contract Builder (No Python Required)
The Generic Custom Contract Builder allows non-programmers, architects, and compliance officers to define architectural rules directly in `buttress.toml` or interactively in the Web UI without writing Python code.

It is implemented by `buttress.contracts.declarative.DeclarativeContract` and registered under the type name `"custom"` (or alias `"declarative"`).

### The 6 Declarative Rule Capabilities

#### 1. `forbidden_dependencies`
Prohibits dependencies between designated module glob patterns.
```toml
[[contracts]]
name = "NoSqlInControllers"
type = "custom"
capability = "forbidden_dependencies"
source_pattern = "app.controllers.*"
forbidden_pattern = "app.db.*, sqlalchemy.*"
allow_indirect = false
as_packages = true
exceptions = ["app.controllers.diagnostics -> app.db.ping"]
```

#### 2. `allowed_dependencies`
Enforces a strict allowlist of permissible outbound dependencies. Any import not declared in `allowed_targets` triggers a violation.
```toml
[[contracts]]
name = "PureDomainAllowlist"
type = "custom"
capability = "allowed_dependencies"
source_pattern = "app.domain.*"
allowed_targets = ["app.domain.*", "typing", "dataclasses", "uuid", "decimal"]
```

#### 3. `max_dependency_limit`
Caps efferent (outbound) or afferent (inbound) coupling to prevent "God Modules" or high-maintenance bottlenecks.
```toml
[[contracts]]
name = "CapServiceCoupling"
type = "custom"
capability = "max_dependency_limit"
modules = ["app.services.*"]
metric = "efferent"
max_count = 8
```

#### 4. `naming_convention`
Enforces standard naming conventions (prefixes, suffixes, or regex) on modules matching a pattern.
```toml
[[contracts]]
name = "EnforceServiceSuffix"
type = "custom"
capability = "naming_convention"
modules = ["app.services.*"]
required_suffix = "_service"
```

#### 5. `module_ownership`
Maps modules to engineering teams and enforces organizational boundary rules.
```toml
[[contracts]]
name = "TeamOwnershipBoundaries"
type = "custom"
capability = "module_ownership"
disallow_cross_boundary = true
allowed_cross_boundary = [
    "frontend_team -> core_services",
    "core_services -> data_platform"
]

[contracts.ownership_map]
frontend_team = ["app.api.*", "app.views.*"]
core_services = ["app.services.*"]
data_platform = ["app.data.*", "app.models.*"]
```

#### 6. `restricted_imports`
Designates sensitive or restricted libraries (e.g. `raw_socket`, `os.system`, `subprocess`) and specifies an explicit allowlist of authorized importer modules.
```toml
[[contracts]]
name = "RestrictSubprocessExecution"
type = "custom"
capability = "restricted_imports"
restricted_targets = ["subprocess", "os.system"]
allowed_importers = ["app.infrastructure.shell_runner"]
```

### Python-Based Custom Contract Plugins
For specialized architectural checks requiring custom graph traversal algorithms, AST inspection, or metadata evaluation, developers write Python contract plugins by inheriting from `buttress.contracts.base.BaseContract`.

### Plugin Discovery, Lifecycle & Registration
Buttress discovers Python contract plugins via three mechanisms:
1. **Direct File Path in `buttress.toml`:**
   ```toml
   [project]
   plugins = [
       ".buttress/plugins/my_custom_contract.py",
       ".buttress/plugins/my_remediation.py"
   ]
   ```
2. **Registration Hook Function in Plugin Module:**
   ```python
   def register_contracts(registry: ContractRegistry) -> None:
       registry.register("my_custom_type", MyCustomContract)
   ```
3. **Setuptools Entry Points (`pyproject.toml`):**
   ```toml
   [project.entry-points."buttress.contracts"]
   custom_audit = "my_package.plugins:AuditContract"
   ```

### Step-by-Step Tutorial: Authoring a Custom Contract Plugin
Create file `.buttress/plugins/max_cycle_depth.py`:
```python
from typing import Sequence
from buttress.contracts.base import BaseContract
from buttress.domain.contract import ContractResult
from buttress.domain.finding import Finding, Severity, compute_finding_fingerprint
from buttress.domain.graph import DependencyGraph

class MaxDepthContract(BaseContract):
    contract_type = "max_depth"

    def __init__(self, name: str, max_depth: int = 4, **kwargs):
        super().__init__(name, contract_type="max_depth", **kwargs)
        self.max_depth = int(max_depth)

    def evaluate(self, graph: DependencyGraph) -> ContractResult:
        findings = []
        for src in graph.nodes:
            for tgt in graph.nodes:
                if src == tgt:
                    continue
                chains = graph.find_all_chains(src, tgt, max_depth=self.max_depth + 1)
                for chain in chains:
                    if len(chain) - 1 > self.max_depth:
                        fp = compute_finding_fingerprint(
                            rule_name=self.name,
                            contract_type=self.contract_type,
                            source_module=src,
                            target_module=tgt,
                        )
                        findings.append(
                            Finding(
                                id=f"depth_{src}_{tgt}",
                                rule_name=self.name,
                                contract_type=self.contract_type,
                                severity=Severity.ERROR,
                                message=f"Dependency chain length {len(chain)-1} exceeds limit of {self.max_depth}: {' -> '.join(chain)}",
                                import_chain=tuple(chain),
                                fingerprint=fp,
                            )
                        )
        return ContractResult(
            contract_name=self.name,
            contract_type=self.contract_type,
            passed=len(findings) == 0,
            findings=tuple(findings),
        )
```
Add to `buttress.toml`:
```toml
[project]
plugins = [".buttress/plugins/max_cycle_depth.py"]

[[contracts]]
name = "EnforceShortChains"
type = "max_depth"
max_depth = 3
```
Run verification:
```bash
buttress check --contract EnforceShortChains
```

---

## 6. CUSTOM REMEDIATION PLUGIN ARCHITECTURE — DETAILED GUIDE

### Architecture & Mechanics of Custom Remediation
The Custom Remediation Plugin Architecture allows organizations to implement automated, domain-aware code refactorings that repair contract violations automatically.

### The `CustomRemediationRule` Interface
Developers inherit from `buttress.remediation.rules.custom.CustomRemediationRule` and implement:
- `can_remediate(finding: Finding, context: Any = None) -> bool`: Predicate asserting whether this rule applies to the violation.
- `evaluate(finding: Finding, context: Any = None) -> RemediationProposal`: Resolves the file, calculates source modifications, generates unified diffs, and constructs a proposal.

### Connecting Contract Violations to Remediation Rules
Violations pass metadata through `finding.details`. Remediation rules inspect `finding.contract_type`, `finding.rule_name`, `finding.target_module`, and `finding.details` to verify compatibility.

### Fixability & Safety Classifications
Every proposal declares:
- `fixability`:
  - `FixabilityStatus.AUTOMATIC`: Can be safely applied without human code entry.
  - `FixabilityStatus.MANUAL`: Requires architectural redesign; provides guidance.
  - `FixabilityStatus.BLOCKED`: Conflicting edits, unreadable files, or syntax errors.
- `safety`:
  - `SafetyClassification.SAFE`: Pure syntactic redirection; zero runtime semantics change.
  - `SafetyClassification.POTENTIAL_BEHAVIORAL_CHANGE`: Reorders imports or alters module load order.
  - `SafetyClassification.REQUIRES_ATTENTION`: Structural inversion.

### AST/CST Transformations & Unified Diff Generation
Rules use `DiffGenerator.compute_diff()` or `self.build_proposal()`. The engine tracks:
- `source_hash_before`: SHA-256 hash of original source code.
- `diff`: Standard unified diff with added/removed line statistics.
- `edits`: Exact character ranges for precision patching.

### Approval, Atomic Writes, Backups, and Undo Rollback
When applying a plan:
1. `TransactionManager` validates file hashes against `source_hash_before`. If a file was modified externally, `StaleFileError` aborts the operation.
2. Original files are mirrored in `.buttress/backups/<tx_id>/`.
3. Modified files are written atomically.
4. Transaction is recorded in `.buttress/remediation_history.json`.
5. Rollback restores backups verbatim and rescans the project.

### Conflict Detection & Post-Fix Rescan Verification
- `ConflictDetector` examines all proposals in a plan. If two proposals target overlapping line ranges in the same file, both are automatically downgraded to `FixabilityStatus.BLOCKED`.
- `PostFixVerifier` triggers an immediate post-mutation scan, comparing active findings against prior findings to guarantee the fix resolved the target issue without regressions.

### Complete Paired Contract & Remediation Plugin Tutorial
Let us pair a contract that bans direct access to `app.legacy.crypto` with an auto-remediation rule that rewires calls to `app.security.vault`.

Create `.buttress/plugins/crypto_facade_pair.py`:
```python
from pathlib import Path
from typing import Sequence
import libcst as cst
from buttress.contracts.base import BaseContract
from buttress.domain.contract import ContractResult
from buttress.domain.finding import Finding, Severity, SourceLocation, compute_finding_fingerprint
from buttress.domain.graph import DependencyGraph
from buttress.remediation.models import FixabilityStatus, RemediationProposal, SafetyClassification
from buttress.remediation.rules.custom import CustomRemediationRule
from buttress.remediation.rules.registry import RemediationRuleRegistry
from buttress.contracts.registry import ContractRegistry

# 1. Custom Contract
class BannedCryptoContract(BaseContract):
    contract_type = "banned_crypto"

    def evaluate(self, graph: DependencyGraph) -> ContractResult:
        findings = []
        for src in graph.nodes:
            for tgt in graph.direct_dependencies(src):
                if tgt == "app.legacy.crypto":
                    edge = graph.get_edge(src, tgt)
                    loc = edge.sites[0].location if edge and edge.sites else None
                    fp = compute_finding_fingerprint(
                        rule_name=self.name,
                        contract_type=self.contract_type,
                        source_module=src,
                        target_module=tgt,
                        relative_file_path=loc.file_path.as_posix() if loc else None,
                    )
                    findings.append(
                        Finding(
                            id=f"banned_crypto_{src}",
                            rule_name=self.name,
                            contract_type=self.contract_type,
                            severity=Severity.ERROR,
                            message=f"Module '{src}' imports deprecated 'app.legacy.crypto'. Use 'app.security.vault' instead.",
                            import_chain=(src, tgt),
                            location=loc,
                            fingerprint=fp,
                            details={"deprecated_target": "app.legacy.crypto"},
                        )
                    )
        return ContractResult(
            contract_name=self.name,
            contract_type=self.contract_type,
            passed=len(findings) == 0,
            findings=tuple(findings),
        )

# 2. Custom Remediation Transformer using LibCST
class CryptoRedirectTransformer(cst.CSTTransformer):
    def leave_ImportFrom(self, original_node: cst.ImportFrom, updated_node: cst.ImportFrom) -> cst.ImportFrom:
        if original_node.module and cst.helpers.get_full_name_for_node(original_node.module) == "app.legacy.crypto":
            return updated_node.with_changes(module=cst.parse_expression("app.security.vault"))
        return updated_node

# 3. Custom Remediation Rule
class RewriteLegacyCryptoRule(CustomRemediationRule):
    rule_id = "rewrite_legacy_crypto"
    name = "Redirect Legacy Crypto to Modern Security Vault"
    supported_contract_types = ("banned_crypto",)
    safety = SafetyClassification.SAFE

    def can_remediate(self, finding: Finding, context=None) -> bool:
        return finding.contract_type == "banned_crypto"

    def evaluate(self, finding: Finding, context=None) -> RemediationProposal:
        full_path, source = self._get_file_and_source(finding, context)
        if not source or not full_path:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation="Source file not readable",
            )

        tree = cst.parse_module(source)
        modified_tree = tree.visit(CryptoRedirectTransformer())
        modified_code = modified_tree.code

        return self.build_proposal(
            finding=finding,
            original_source=source,
            modified_source=modified_code,
            file_path=full_path,
            explanation="Rewrote deprecated 'app.legacy.crypto' imports to 'app.security.vault'.",
        )

# 4. Registration Hooks
def register_contracts(registry: ContractRegistry) -> None:
    registry.register("banned_crypto", BannedCryptoContract)

def register_remediation_rules(registry: RemediationRuleRegistry) -> None:
    registry.register(RewriteLegacyCryptoRule())
```

Execute the full paired lifecycle:
```bash
# 1. Run check to detect violation
buttress check

# 2. Inspect fixability
buttress fix --list

# 3. Preview unified diff
buttress fix --preview --rule rewrite_legacy_crypto

# 4. Apply fix atomically
buttress fix --apply --rule rewrite_legacy_crypto --yes

# 5. Confirm clean architecture
buttress check

# 6. If rollback needed:
buttress fix --history
buttress fix --undo <tx_id>
```

---

## 7. BUILT-IN AUTO-REMEDIATION — DETAILED GUIDE

### The 6 Standard Remediation Rules

| Rule ID | Name | Applicable Contracts | Transformation Performed |
| :--- | :--- | :--- | :--- |
| `remove_unused_forbidden_import` | Remove Unused Forbidden Import | `forbidden`, `layers`, `independence`, `module_policy` | Analyzes AST for symbol usage. If an imported symbol is completely unused, removes the `import` statement or removes specific symbol from `from x import y, z`. |
| `type_checking_guard` | Wrap Type-Only Import in Guard | All contracts | If an imported symbol is used *strictly* as a PEP 484 type annotation, wraps the import in `if TYPE_CHECKING:` and adds `from typing import TYPE_CHECKING`. |
| `replace_with_public_facade` | Replace Private Import with Public Facade | `protected`, `public_interface` | Rewires internal private imports (e.g. `from app.data._models import User`) to the exposed root facade (`from app.data import User`). |
| `module_policy_deprecation` | Module Policy Deprecation Notice | `module_policy` | Inserts structured deprecation warnings and migration guidance directly above violating imports. |
| `remove_stale_ignore_comment` | Remove Stale Architecture Ignore | All contracts | Scans for `# buttress: ignore` comments on lines that no longer trigger contract violations and cleans them up. |
| `lazy_import_wrapper` | Lazy Import Wrapper | `acyclic_siblings`, cycles | Defers module-level circular imports into function scopes to eliminate startup import deadlocks. |

### CLI, UI, API, and SDK Workflows
- **CLI:**
  ```bash
  buttress fix --list
  buttress fix --preview --all
  buttress fix --apply --all
  ```
- **Web UI:**
  Navigate to **Remediation** in the left sidebar. Review proposal cards with colorized unified diffs, click **Apply Fix**, or click **Apply All Fixes**.
- **REST API:**
  `POST /api/v1/remediations/apply` with JSON payload `{"plan_id": "...", "proposal_ids": [...]}`.
- **Python SDK:**
  ```python
  service = RemediationService(project_root=Path("."))
  plan = service.create_plan(findings, project)
  record, verification = service.apply_plan(plan, project)
  ```

### Safety Limits: When Auto-Fix Must Not Be Attempted
Buttress's safety engine enforces that auto-remediation is **never** attempted when:
1. **Ambiguous Symbol Bindings:** A wildcard import (`from module import *`) obscures symbol origins.
2. **Dynamic Name Lookups:** Code invokes `importlib.import_module()` or accesses `getattr(sys.modules[...])`.
3. **Overlapping Multi-Proposal Conflicts:** Two fixes edit the same lines; both are blocked until sequenced.
4. **Stale Source Hashes:** File changed on disk between proposal preview and application (`StaleFileError`).
5. **Structural Domain Inversions:** A High-level business contract violation requires new interfaces or dependency injection; classified as `FixabilityStatus.MANUAL`.

---

## 8. REST API REFERENCE

### Server Configuration & Authentication
The visual platform serves a REST API on `http://127.0.0.1:8765/api/v1/`. Requests and responses use standard `application/json`.

### Exhaustive Endpoint Catalog & Payloads

| Method | Endpoint Route | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/project` | Fetch project root, configuration metadata, package roots, and scan summary. |
| `POST` | `/api/v1/scan` | Trigger full static re-scan of codebase. Optional payload: `{"force": true}`. |
| `GET` | `/api/v1/graph` | Retrieve entire module dependency graph (nodes, edges, coupling statistics). |
| `GET` | `/api/v1/modules/{module_id}` | Detailed inspection of single module (inbound/outbound imports, sites, policies). |
| `GET` | `/api/v1/cycles` | Compute and return all circular dependency loops. |
| `GET` | `/api/v1/contracts/types` | List all registered contract types (built-in, custom builder, custom plugins). |
| `GET` | `/api/v1/contracts` | List all declared contracts in `buttress.toml`. |
| `POST` | `/api/v1/contracts` | Create and persist new contract to `buttress.toml`. |
| `PUT` | `/api/v1/contracts/{name}` | Update existing contract configuration. |
| `DELETE`| `/api/v1/contracts/{name}` | Delete contract from `buttress.toml`. |
| `POST` | `/api/v1/check` | Execute architectural check across all contracts; return findings and summary. |
| `GET` | `/api/v1/violations/{id}` | Retrieve comprehensive diagnostic data for specific violation finding. |
| `GET` | `/api/v1/baseline` | Retrieve current baseline file contents. |
| `POST` | `/api/v1/baseline` | Update baseline snapshot with current active findings. |
| `GET` | `/api/v1/baseline/diff` | Return diff between baseline and active findings. |
| `GET` | `/api/v1/sync/preview` | Preview module policy synchronization diffs. |
| `POST` | `/api/v1/sync/apply` | Apply module policy synchronization to disk. |
| `GET` | `/api/v1/test-impact` | Compute tests affected by modified Git files. |
| `GET` | `/api/v1/reports/export` | Export compliance report (`?format=json|markdown|html`). |
| `GET` | `/api/v1/remediations/rules` | List all registered remediation rules. |
| `GET` | `/api/v1/remediations/plan` | Generate complete remediation plan with diffs and fixability statuses. |
| `GET` | `/api/v1/remediations/preview/{id}` | Generate unified diff preview for specific finding. |
| `POST` | `/api/v1/remediations/apply` | Apply remediation plan or selected proposals atomically. |
| `GET` | `/api/v1/remediations/history`| List historical applied remediation transactions. |
| `POST` | `/api/v1/remediations/undo` | Rollback an applied transaction by ID (`{"tx_id": "..."}`). |
| `GET` | `/api/v1/health` | System health check, cache stats, and server status. |

### Executable `curl` Command Examples

```bash
# 1. Trigger project scan
curl -X POST http://127.0.0.1:8765/api/v1/scan \
     -H "Content-Type: application/json" -d '{"force": true}'

# 2. Check architecture contracts
curl -X POST http://127.0.0.1:8765/api/v1/check

# 3. Create a Generic Custom Contract
curl -X POST http://127.0.0.1:8765/api/v1/contracts \
     -H "Content-Type: application/json" \
     -d '{
       "name": "NoDirectSqlFromControllers",
       "type": "custom",
       "capability": "forbidden_dependencies",
       "source_modules": ["app.controllers.*"],
       "forbidden_modules": ["app.data.sql.*"],
       "severity": "error",
       "description": "Controllers must use domain services."
     }'

# 4. Retrieve auto-remediation plan
curl -X GET http://127.0.0.1:8765/api/v1/remediations/plan

# 5. Apply remediation plan
curl -X POST http://127.0.0.1:8765/api/v1/remediations/apply \
     -H "Content-Type: application/json" \
     -d '{
       "plan_id": "plan_1731945600_a1b2c3",
       "proposal_ids": ["prop_forbidden_1_remove_unused"]
     }'

# 6. Rollback remediation transaction
curl -X POST http://127.0.0.1:8765/api/v1/remediations/undo \
     -H "Content-Type: application/json" \
     -d '{"tx_id": "tx_1731945600_a1b2c3d4"}'
```

---

## 9. PYTHON SDK REFERENCE

### Core SDK Architecture & Imports
The Buttress Python SDK provides clean, fully-typed programmatic bindings under `buttress.api`:

```python
from buttress.api import (
    Project,
    check_project,
    scan_project,
    build_dependency_graph,
    generate_baseline,
    compare_baseline,
    RemediationService,
    ContractRegistry,
    RemediationRuleRegistry,
)
```

### The `Project` Class
The central stateful application facade:
```python
from pathlib import Path
from buttress.api import Project

# Open project in current directory
project = Project.open(root=Path("."))

# Run static analysis
scan_result = project.scan(force=True)
print(f"Scanned {len(scan_result.modules)} modules.")

# Access dependency graph
graph = project.graph
cycles = graph.find_cycles()
print(f"Detected {len(cycles)} cycles.")

# Evaluate architectural contracts
findings, warnings, summary = project.check()
print(f"Violations: {len(findings)}, Passed: {summary.passed}")
```

### Programmatic Contracts, Remediation & Transactions
```python
from pathlib import Path
from buttress.api import Project, RemediationService
from buttress.contracts.declarative import DeclarativeContract

# 1. Open project
project = Project.open(root=Path("."))

# 2. Programmatically evaluate a Declarative Contract
contract = DeclarativeContract(
    name="EnforceDomainPurity",
    capability="allowed_dependencies",
    source_modules=["app.domain.*"],
    allowed_targets=["app.domain.*", "typing", "dataclasses"],
)
result = contract.evaluate(project.graph)
print(f"Contract {contract.name} passed: {result.passed}")

# 3. Initialize Remediation Service
remediation_service = RemediationService(project_root=project.root_path)

# 4. Generate Remediation Plan
plan = remediation_service.create_plan(result.findings, project)
for prop in plan.proposals:
    print(f"Proposal: {prop.rule_name} | Fixability: {prop.fixability.value}")
    if prop.diff:
        print(prop.diff.unified_diff)

# 5. Apply Plan Atomically
if plan.eligible_proposals:
    record, verification = remediation_service.apply_plan(plan, project)
    print(f"Applied Transaction: {record.tx_id} | Verified: {verification.status.value}")

    # 6. Undo Rollback
    rollback_record, rollback_ver = remediation_service.rollback(record.tx_id, project)
    print(f"Rollback status: {rollback_record.rolled_back}")
```

---

## 10. WEB UI GUIDE

### Desktop Visual Platform Architecture
The Buttress Web UI is a local, high-performance single-page application built with zero external runtime JavaScript dependencies.

### 11 Specialized Interactive Views
1. **Overview View (`#view-overview`):** High-level architectural health scorecard, modularity index, contract pass rates, total violation counts, and active drift alerts.
2. **Architecture View (`#view-architecture`):** Interactive visualization canvas supporting package zooming, hierarchical clustering, and dependency edge filtering, alongside a table toggle.
3. **Dependencies View (`#view-dependencies`):** Module-by-module matrix detailing afferent/efferent coupling counts and direct circular dependency loop inspection.
4. **Contracts Studio View (`#view-contracts`):** Complete contract lifecycle studio:
   - Grouped selector: **Built-in Contracts**, **Custom Contract Builder** (`custom`), and **Custom Plugins**.
   - Reactive capability subforms for all 6 declarative capabilities.
   - Contract cards with purple badges, parameter badges, edit, duplicate, and delete actions.
5. **Violations View (`#view-violations`):** Triage dashboard for active findings, filterable by severity, contract name, or file path.
6. **Remediation Console (`#view-remediation`):** The One-Click Auto-Remediation console:
   - Displays fixability badges (`AUTOMATIC`, `MANUAL`, `BLOCKED`).
   - Side-by-side unified diff viewers with line add/remove counters.
   - **Fix All** and individual **Apply Fix** buttons.
   - Historical transaction drawer with one-click **Undo Rollback**.
7. **Baselines View (`#view-baselines`):** Freeze debt snapshots, review suppressed findings, and view baseline drift.
8. **Test Impact View (`#view-test_impact`):** Live Git change calculator displaying tests affected by uncommitted changes.
9. **Reports View (`#view-reports`):** Export compliance summaries to Markdown, JSON, or HTML.
10. **Health Diagnostics View (`#view-health`):** Real-time server status, analysis cache stats, and rule registry counts.
11. **Settings View (`#view-settings`):** Manage project roots, cache toggles, ignore comments, and log verbosity.

---

## 11. PRACTICAL END-TO-END TUTORIALS

### Tutorial 1: Installing and Initializing a Clean Project
```bash
# 1. Install Buttress
pip install buttress

# 2. Navigate to your project
cd my_fastapi_app

# 3. Initialize Buttress configuration
buttress init --preset layered

# 4. Verify generated buttress.toml
cat buttress.toml

# 5. Run initial architecture check
buttress check
```

### Tutorial 2: Enforcing Layered Architecture in a Monorepo
Add to `buttress.toml`:
```toml
[[contracts]]
name = "StrictThreeTierArchitecture"
type = "layers"
layers = [
    "app.routers",
    "app.services",
    "app.repositories"
]
containers = ["app"]
closed = true
```
Execute enforcement:
```bash
buttress check --contract StrictThreeTierArchitecture
```

### Tutorial 3: Defining a Declarative Custom Contract via Web UI
1. Launch UI: `buttress show`.
2. Click **Contracts** in sidebar.
3. Click **+ Add Contract**.
4. Select **Contract Type**: `custom - Declarative Architecture Rule Builder`.
5. Select **Rule Capability**: `Max Dependency Limit`.
6. Set **Module Pattern**: `app.services.*`.
7. Set **Metric**: `Efferent (Outbound)` and **Max Allowed Count**: `5`.
8. Click **Save to buttress.toml**.
9. The rule is immediately persisted and active in CI.

### Tutorial 4: Developing a Standalone Python Contract Plugin
Create `.buttress/plugins/single_responsibility.py`:
```python
from buttress.contracts.base import BaseContract
from buttress.domain.contract import ContractResult
from buttress.domain.finding import Finding, Severity, compute_finding_fingerprint
from buttress.domain.graph import DependencyGraph

class SingleResponsibilityContract(BaseContract):
    contract_type = "single_responsibility"

    def evaluate(self, graph: DependencyGraph) -> ContractResult:
        findings = []
        for node in graph.nodes:
            deps = list(graph.direct_dependencies(node))
            if len(deps) > 10:
                fp = compute_finding_fingerprint(self.name, self.contract_type, node)
                findings.append(
                    Finding(
                        id=f"srp_{node}",
                        rule_name=self.name,
                        contract_type=self.contract_type,
                        severity=Severity.ERROR,
                        message=f"Module '{node}' violates Single Responsibility Principle with {len(deps)} direct dependencies.",
                        import_chain=(node,),
                        fingerprint=fp,
                    )
                )
        return ContractResult(self.name, self.contract_type, len(findings) == 0, tuple(findings))
```
Add to `buttress.toml`:
```toml
[project]
plugins = [".buttress/plugins/single_responsibility.py"]

[[contracts]]
name = "MaxCouplingRule"
type = "single_responsibility"
```

### Tutorial 5: Implementing an AST-Driven Custom Remediation Plugin
See Section 6 for full implementation of `RewriteLegacyCryptoRule` utilizing `CustomRemediationRule` and `libcst`.

### Tutorial 6: Pair Workflow: Contract $\rightarrow$ Violation $\rightarrow$ Auto-Fix $\rightarrow$ Rollback
```bash
# 1. Run check to detect violation
buttress check

# 2. View fixability plan
buttress fix --list

# 3. Preview diff
buttress fix --preview --all

# 4. Apply fix
buttress fix --apply --all --yes

# 5. Verify clean codebase
buttress check

# 6. Rollback if needed
buttress fix --history
buttress fix --undo <tx_id>
```

### Tutorial 7: Managing Baseline Technical Debt During Migrations
```bash
# 1. Freeze 24 existing violations into baseline
buttress baseline update

# 2. Verify CI passes with exit code 0
buttress check
echo $?  # 0

# 3. Introducing a new violation causes exit code 1
echo "import app.data.db" >> app/presentation/views.py
buttress check
echo $?  # 1

# 4. View baseline diff showing only the 1 newly introduced violation
buttress baseline diff
```

### Tutorial 8: Automated CI Quality Gate with Exit Code Handling
In GitHub Actions (`.github/workflows/architecture.yml`):
```yaml
name: Architecture Quality Gate

on: [push, pull_request]

jobs:
  buttress-gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install Buttress
        run: pip install buttress
      - name: Run Architecture Enforcement
        run: buttress check --strict
```

### Tutorial 9: Programmatic Automation with Python SDK
See Section 9 for complete executable script.

### Tutorial 10: Headless REST API Integration with Remote Dashboards
```python
import requests

BASE_URL = "http://127.0.0.1:8765/api/v1"

# Fetch health and metrics
health = requests.get(f"{BASE_URL}/health").json()
project = requests.get(f"{BASE_URL}/project").json()
check = requests.post(f"{BASE_URL}/check").json()

print(f"Architecture Status: {check['summary']['passed']}")
print(f"Total Violations: {check['summary']['violations_count']}")
```

---

## 12. TROUBLESHOOTING & LIMITATIONS

### Diagnostic Guide & `buttress doctor`
Run `buttress doctor` whenever an unexpected error occurs. It performs live self-tests on Python environment compatibility, LibCST parsing, configuration schema validation, and cache integrity.

### Common Errors & Resolutions

#### 1. `Configuration Error [CFG-001]: Malformed buttress.toml`
- **Cause:** Syntax error in TOML or unrecognized parameter name in a contract definition.
- **Resolution:** Validate TOML formatting. Run `buttress contracts list --json` to verify supported field names for each contract type.

#### 2. `SecurityTraversalError: Plugin file path resolves outside project root`
- **Cause:** A plugin path in `buttress.toml` uses directory traversal (`../../outside.py`) to escape the workspace sandbox.
- **Resolution:** Place all custom plugins within project boundaries (e.g. `.buttress/plugins/`).

#### 3. `StaleFileError: File 'app/service.py' modified since proposal preview`
- **Cause:** The target source file was modified on disk between the time the diff preview was computed and the user clicked Apply.
- **Resolution:** Buttress aborted the modification to prevent silent code corruption. Re-run `buttress fix --preview` to generate a fresh proposal matching the current source hash.

#### 4. `Exit Code 1: Architectural Violation`
- **Cause:** Active code violates declared architectural contracts.
- **Resolution:** Either refactor the offending import, run `buttress fix --apply` to automatically remediate, or add an approved exception in `buttress.toml`.

### Architectural Boundaries & Unsupported Capabilities
- **Dynamically Generated Module Names:** Imports constructed via runtime string concatenation (e.g. `importlib.import_module("app." + user_input)`) cannot be statically determined without executing the code.
- **Compiled C-Extensions:** `.so` / `.pyd` binary libraries are treated as external leaf nodes; internal C-level symbols are not disassembled.
- **Non-Python Source Files:** Buttress specializes strictly in Python. Polyglot boundaries (e.g. Python calling JavaScript microservices over HTTP) are modeled at network/API service boundaries.

---
*End of Documentation. Generated and verified against Buttress codebase v0.2.0a1.*
