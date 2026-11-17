# Buttress — Configuration System Specification

**Product:** Buttress  
**Document:** Configuration Architecture and Reference  
**Primary Format:** TOML  
**Supported Locations:** `pyproject.toml`, `buttress.toml`  
**Stage:** Stage 1  
**Purpose:** Define project discovery, source roots, workspaces, modules, contracts, policies and analysis behaviour.

---

# 1. Configuration Philosophy

Buttress must provide a comprehensive yet understandable configuration system.

The configuration system must support:

- Small Python applications.
- Python libraries.
- Multi-package projects.
- Monorepositories.
- Namespace packages.
- Large enterprise codebases.
- Multiple development teams.
- Domain-specific architecture policies.
- Custom contracts.
- CI/CD enforcement.

The system must be easy for developers to understand and predictable for automated tooling.

## 1.1 Core principles

1. TOML is the primary configuration format.
2. Native `pyproject.toml` integration is mandatory.
3. Standalone configuration must be supported.
4. All configuration must have typed models.
5. All configuration must undergo schema and semantic validation.
6. Invalid configuration must never be silently accepted.
7. Configuration must support multiple source roots and workspaces.
8. Modules and contracts must have stable identities.
9. Policy precedence must be deterministic.
10. Configuration must support gradual adoption.
11. Enterprise configuration must be manageable across domains.
12. The CLI and Python API must use the same configuration model.
13. JSON Schema must be generated from the authoritative configuration definitions.
14. Configuration changes must not silently weaken architectural enforcement.

---

# 2. Supported Configuration Formats

Buttress must support two primary configuration locations.

## 2.1 `pyproject.toml`

This is the recommended default for most Python projects.

Configuration must be placed under:

```toml
[tool.buttress]
```

Example:

```toml
[project]
name = "my-project"
version = "1.0.0"

[tool.buttress]
schema_version = 1

source_roots = ["src"]
```

Advantages:

- Uses an existing Python project configuration file.
- Avoids introducing another configuration file.
- Works naturally with Python packaging tools.
- Supports standard TOML editors and validators.
- Keeps project metadata and architecture tooling together.

## 2.2 Standalone `buttress.toml`

Recommended for:

- Large monorepositories.
- Projects with extensive architectural policies.
- Repositories where architecture configuration is maintained separately.
- Organizations with independent architecture governance.

Example:

```toml
[buttress]
schema_version = 1

source_roots = [
    "packages/core/src",
    "packages/api/src"
]
```

The standalone configuration must support the same schema and capabilities as the `pyproject.toml` configuration.

The loader must normalize both formats into the same internal configuration model.

## 2.3 Configuration structure equivalence

| Location | Root table |
|---|---|
| `pyproject.toml` | `[tool.buttress]` |
| `buttress.toml` | `[buttress]` |

The contents below the root must otherwise be equivalent.

Buttress must not maintain separate configuration implementations for the two formats.

## 2.4 Other formats

TOML is the authoritative configuration format.

YAML and JSON are not required as primary configuration formats in Stage 1.

JSON remains available for machine-readable output and JSON Schema.

Legacy Import Linter or Tach configuration files must not be silently interpreted as Buttress configuration. Provide an explicit migration mechanism where practical.

---

# 3. Configuration Discovery

## 3.1 Default discovery order

When no explicit `--config` argument is provided:

1. Determine the project root.
2. Search for `buttress.toml` at the project root.
3. If absent, search `pyproject.toml` for `[tool.buttress]`.
4. Resolve explicitly referenced workspace and domain configuration.
5. Validate the complete effective configuration.

If both standalone and embedded configuration exist, Buttress must not merge them automatically.

The user must select the intended configuration explicitly.

## 3.2 Explicit configuration

Example:

```bash
buttress check --config ./buttress.toml
```

Support repeated explicit configuration paths where required by enterprise workspace configurations.

All paths must be validated before analysis begins.

## 3.3 Configuration location

Configuration file paths should be resolved using the documented project root.

Relative paths inside a configuration file should be interpreted relative to the file's containing project or domain root, as defined by that configuration section.

The exact rule must be consistent across supported platforms.

## 3.4 Configuration diagnostics

If Buttress cannot find configuration:

```text
Buttress configuration was not found.

Run:

  buttress init

to initialize the current project.
```

If multiple configuration candidates exist:

```text
Multiple Buttress configurations were detected.

Please specify the configuration explicitly:

  buttress check --config buttress.toml
```

Never silently pick an arbitrary file from an ambiguous configuration setup.

---

# 4. Root Configuration Schema

The root configuration table defines project-wide behaviour.

Example:

```toml
[tool.buttress]

schema_version = 1

source_roots = ["src"]

exclude = [
    "build/",
    "dist/",
    "docs/",
    ".venv/",
    "__pycache__/"
]

respect_gitignore = "if_git_repo"

include_external_packages = true

root_packages = [
    "app"
]
```

## 4.1 Root configuration properties

| Property | Type | Description |
|---|---|---|
| `schema_version` | Integer | Configuration schema version |
| `project_root` | String | Optional project-root override |
| `source_roots` | Array | Python source roots |
| `root_packages` | Array | First-party root package identities |
| `exclude` | Array | Excluded paths or patterns |
| `respect_gitignore` | String or Boolean | Git ignore behaviour |
| `include_external_packages` | Boolean | Include external dependencies in the graph |
| `default_workspace` | String | Default workspace selection |
| `fail_on` | String | Default enforcement threshold |
| `strict_analysis` | Boolean | Whether incomplete analysis fails checks |

Unknown root properties must produce validation errors.

---

# 5. Project Configuration

A dedicated project section can contain higher-level project metadata.

```toml
[tool.buttress.project]

name = "my-project"

description = "Architecture enforcement for the application."

python_version = "3.12"

default_workspace = "main"
```

Supported fields:

| Field | Description |
|---|---|
| `name` | Project identifier |
| `description` | Human-readable description |
| `python_version` | Python version targeted by analysis |
| `default_workspace` | Default workspace |
| `owner` | Project-level owner |
| `tags` | Project classification |

The Python version used for source analysis must not automatically be assumed to be the interpreter running Buttress.

The target version and running interpreter are separate concepts.

---

# 6. Source Roots and Project Discovery

Source roots identify directories from which Python modules should be discovered.

## Example

```toml
[tool.buttress]

source_roots = [
    "src",
    "plugins",
    "scripts"
]
```

Support:

- One source root.
- Multiple source roots.
- `src/` layouts.
- Traditional project-root layouts.
- Workspace-specific source roots.
- Namespace package portions.
- Nested source directories.

## 6.1 Source root validation

Validate that:

- Configured directories exist.
- Paths are accessible.
- Paths do not unintentionally overlap.
- Duplicate roots are detected.
- Workspace ownership is unambiguous where required.
- Import-name collisions are identified.

An overlapping source root must not cause a source file to be scanned twice or assigned inconsistent module identities.

## 6.2 Root packages

Support:

```toml
root_packages = [
    "app",
    "shared",
    "plugins"
]
```

This preserves the useful root-package model available in Import Linter.

Root packages identify package boundaries used in dependency analysis.

They must not be confused with filesystem source roots.

## 6.3 Excluded paths

```toml
exclude = [
    "build/",
    "dist/",
    "**/__pycache__/",
    "**/.venv/",
    "generated/"
]
```

Requirements:

- Relative paths.
- Glob expressions.
- Recursive matching.
- Consistent separators.
- Platform-independent matching semantics.
- Explicit exclusion reporting.
- Exclusion precedence.

Use forward slashes in configuration patterns on every platform.

## 6.4 `.gitignore` support

```toml
respect_gitignore = "if_git_repo"
```

Supported modes:

- `true`: Always respect applicable `.gitignore` rules.
- `"if_git_repo"`: Respect Git ignore rules only for the associated repository.
- `false`: Do not use `.gitignore` for source exclusion.

Buttress must clearly explain which files were excluded.

A source file excluded by `.gitignore` must not disappear without trace from debug or discovery diagnostics.

---

# 7. Analysis Configuration

Analysis settings determine how Python source code is interpreted.

Example:

```toml
[tool.buttress.analysis]

python_version = "3.12"

include_external_packages = true

type_checking_imports = "include"

dynamic_imports = "detect"

lazy_imports = "include"

include_tests = false

strict_resolution = false
```

## 7.1 Python version

The target Python version affects:

- Syntax compatibility.
- Standard-library classification.
- Conditional imports.
- Version-specific modules.
- Parsing behaviour.

Support an explicit Python version and a documented fallback to project metadata or the running interpreter.

The selected version must be recorded in the analysis context and cache fingerprint.

## 7.2 External imports

```toml
include_external_packages = true
```

Controls whether external package relationships are included in graph analysis.

Buttress must distinguish inclusion in the graph from analysis of the external package's own implementation.

These are separate capabilities.

## 7.3 Type-checking imports

```toml
type_checking_imports = "include"
```

Supported values:

- `include`
- `exclude`
- `separate`

Meaning:

- `include`: Treat type-checking imports as graph dependencies.
- `exclude`: Omit them from ordinary dependency enforcement.
- `separate`: Retain them as explicitly classified type-only dependencies.

The `separate` mode should be the recommended setting for Buttress because it allows both runtime and typing architecture to be analysed without losing information.

Per-module and per-contract settings can override the global classification behaviour according to documented precedence.

## 7.4 Dynamic imports

```toml
dynamic_imports = "detect"
```

Supported modes:

- `detect`: Recognize statically resolvable dynamic imports and report unresolved cases.
- `strict`: Treat unresolved dynamic imports as an analysis problem.
- `ignore`: Exclude recognized dynamic import mechanisms from architectural analysis.

`ignore` must not be the recommended default.

## 7.5 Lazy imports

```toml
lazy_imports = "include"
```

Allow:

- `include`
- `separate`
- `exclude`

Lazy import classification must be preserved even when it is included in the graph.

## 7.6 Test source analysis

```toml
include_tests = false
```

Tests can be analysed through separate test configuration.

The default should prevent test-only dependencies from unexpectedly altering the production architecture model.

Test-impact analysis may still use test source imports through its dedicated analysis scope.

---

# 8. Workspace Configuration

Buttress must treat workspaces as first-class project entities.

## Example repository

```text
repository/
│
├── pyproject.toml
├── packages/
│   ├── core/
│   │   ├── pyproject.toml
│   │   └── src/
│   │       └── core/
│   │
│   ├── payments/
│   │   ├── pyproject.toml
│   │   └── src/
│   │       └── payments/
│   │
│   └── authentication/
│       ├── pyproject.toml
│       └── src/
│           └── authentication/
```

## Configuration

```toml
[[tool.buttress.workspaces]]
name = "core"
root = "packages/core"
source_roots = ["src"]
root_packages = ["core"]

[[tool.buttress.workspaces]]
name = "payments"
root = "packages/payments"
source_roots = ["src"]
root_packages = ["payments"]

[[tool.buttress.workspaces]]
name = "authentication"
root = "packages/authentication"
source_roots = ["src"]
root_packages = ["authentication"]
```

## 8.1 Workspace properties

| Property | Description |
|---|---|
| `name` | Unique workspace identifier |
| `root` | Workspace filesystem root |
| `source_roots` | Source roots relative to workspace |
| `root_packages` | Import package identities |
| `project_file` | Optional Python project configuration path |
| `owner` | Responsible team |
| `domain` | Architecture domain |

## 8.2 Workspace behaviour

- Every workspace must be discoverable independently.
- Each workspace can have its own Python packaging metadata.
- Dependencies between workspaces must be resolved.
- All workspaces must contribute to a unified repository graph.
- Policies can operate locally or across workspaces.
- Reports can be generated for one workspace or the complete repository.
- Cross-workspace violations must identify both workspace identities.

A first-party workspace import must not be classified as an external third-party dependency merely because it is installed in editable mode.

---

# 9. Module Configuration

Module declarations define the architectural units of the project.

They are central to Tach-style dependency enforcement.

## 9.1 Basic module definition

```toml
[[tool.buttress.modules]]
path = "app.api"

depends_on = [
    "app.services"
]
```

## 9.2 Module properties

| Property | Type | Description |
|---|---|---|
| `path` | String | Module or package expression |
| `paths` | Array | Group several modules under identical settings |
| `depends_on` | Array | Allowed dependencies |
| `cannot_depend_on` | Array | Prohibited dependencies |
| `layers` | Table | Layer membership by dimension |
| `layer` | String | Single-dimension compatibility shorthand |
| `visibility` | Array | Allowed importers |
| `utility` | Boolean | Utility-module behaviour |
| `unchecked` | Boolean | Exempt configured imports from selected checks |
| `description` | String | Module purpose |
| `owner` | String | Responsible team |
| `domain` | String | Architecture domain |
| `tags` | Array | Classification |

## 9.3 Grouping modules

Support:

```toml
[[tool.buttress.modules]]
paths = [
    "app.billing",
    "app.orders",
    "app.inventory"
]

depends_on = [
    "app.database",
    "app.domain"
]
```

This is shorthand for applying identical policies to multiple modules.

## 9.4 Wildcard declarations

```toml
[[tool.buttress.modules]]
path = "app.services.**"

depends_on = [
    "app.repositories.**"
]
```

Support glob patterns.

More specific declarations must override broad defaults deterministically.

Contradictory equally specific declarations must produce validation errors.

## 9.5 Utility modules

```toml
[[tool.buttress.modules]]
path = "app.common"
utility = true
```

Utility modules can be available without requiring individual dependency declarations.

However, utility status must not bypass hard prohibitions, layer direction or public-interface restrictions.

## 9.6 Unchecked modules

```toml
[[tool.buttress.modules]]
path = "app.legacy"
unchecked = true
```

Unchecked modules:

- Remain visible in the graph.
- Are identified in reports.
- Are excluded from the configured outgoing dependency validation.
- Can gradually be brought under enforcement.

Unchecked must not mean that the module is excluded from source discovery or analysis.

## 9.7 Root module policy

Support configurable handling of source code not assigned to an explicit module.

```toml
[tool.buttress.dependencies]

root_module = "ignore"
```

Supported values:

| Value | Meaning |
|---|---|
| `ignore` | Do not enforce ordinary module policies for unassigned root code |
| `allow` | Treat it as an explicit root module requiring permitted dependencies |
| `dependencies_only` | Allow root dependencies but prevent other modules from depending on root code |
| `forbid` | Require all relevant code to belong to explicit modules |

This preserves the useful Tach root-module behaviour.

Strict projects should prefer `forbid`.

---

# 10. Dependency Configuration

## 10.1 Default dependency policy

```toml
[tool.buttress.dependencies]

default = "allow"

exact = false

forbid_circular_dependencies = true
```

### Default policy modes

- `allow`: Unspecified ordinary dependencies are permitted.
- `deny`: Dependencies must be explicitly permitted.
- `explicit`: Apply strict declaration-based dependency enforcement.

For new projects, `allow` provides a less disruptive onboarding experience.

Enterprise teams should normally adopt `deny` or `explicit` once module declarations are established.

## 10.2 Allowed dependencies

```toml
[[tool.buttress.modules]]
path = "app.services"

depends_on = [
    "app.repositories",
    "app.domain"
]
```

## 10.3 Forbidden dependencies

```toml
[[tool.buttress.modules]]
path = "app.database"

cannot_depend_on = [
    "app.api",
    "app.services"
]
```

Explicit prohibition must take precedence over ordinary permission.

## 10.4 Exact mode

```toml
[tool.buttress.dependencies]

exact = true
```

Detect dependency declarations that are not being used.

This helps eliminate stale architectural permissions.

## 10.5 Deprecated dependencies

```toml
[[tool.buttress.modules]]
path = "app.services"

depends_on = [
    { path = "app.legacy", deprecated = true }
]
```

Optional metadata should include:

- Reason.
- Removal deadline.
- Migration guidance.
- Owner.

Deprecated relationships remain permitted until their configured policy says otherwise.

---

# 11. Layer Configuration

Buttress must support both traditional ordered layers and Tach-style layer policies.

## 11.1 Basic layer definition

```toml
[tool.buttress.layers.application]

order = [
    "presentation",
    "application",
    "domain",
    "infrastructure"
]
```

The order is from highest to lowest.

## 11.2 Layer assignments

```toml
[[tool.buttress.modules]]
path = "app.api"

layers = {
    application = "presentation"
}

[[tool.buttress.modules]]
path = "app.services"

layers = {
    application = "application"
}

[[tool.buttress.modules]]
path = "app.domain"

layers = {
    application = "domain"
}
```

## 11.3 Closed layers

```toml
[tool.buttress.layers.application]

order = ["presentation", "application", "domain", "infrastructure"]

closed = ["application"]
```

A higher layer must not bypass a closed intermediate layer to access a lower layer directly.

## 11.4 Explicit dependencies

```toml
[tool.buttress.layers.application]

explicit_dependencies = true
```

When enabled, cross-layer dependencies must also appear in the relevant `depends_on` declarations.

## 11.5 Optional layers and containers

For Import Linter compatibility, contracts must be able to express:

```toml
[[tool.buttress.contracts]]
id = "domain-containers"
type = "layers"

layers = [
    "api",
    "(services)",
    "domain"
]

containers = [
    "app.payments",
    "app.orders"
]
```

A missing optional layer must not fail a contract.

## 11.6 Multi-dimensional architecture

```toml
[tool.buttress.layers.responsibility]

order = [
    "api",
    "services",
    "repositories",
    "database"
]

[tool.buttress.layers.stability]

order = [
    "stable",
    "internal",
    "experimental"
]

[tool.buttress.layers.deployment]

order = [
    "public",
    "private"
]
```

Assign independent values to each module.

A module can belong to one layer in each dimension.

Each dimension must be validated independently.

Do not combine several dimensions into a single ambiguous ordering.

---

# 12. Contract Configuration

All contracts must be defined through a common array-of-tables structure.

## 12.1 Standard structure

```toml
[[tool.buttress.contracts]]

id = "unique-contract-id"

name = "Readable Contract Name"

type = "forbidden"

enabled = true

severity = "error"

description = "What this contract enforces."

rationale = "Why this restriction exists."

guidance = "How developers should fix violations."
```

## 12.2 Contract-specific fields

The remaining fields depend on the selected contract type.

Example forbidden contract:

```toml
[[tool.buttress.contracts]]

id = "database-isolation"

type = "forbidden"

source_modules = [
    "app.database"
]

forbidden_modules = [
    "app.api"
]

as_packages = true

allow_indirect_imports = false

ignore_imports = []
```

Example protected contract:

```toml
[[tool.buttress.contracts]]

id = "private-token-storage"

type = "protected"

protected_modules = [
    "app.authentication.internal"
]

allowed_importers = [
    "app.authentication"
]

as_packages = true
```

Example independence contract:

```toml
[[tool.buttress.contracts]]

id = "business-domain-independence"

type = "independence"

modules = [
    "app.payments",
    "app.inventory",
    "app.notifications"
]
```

Example acyclic-sibling contract:

```toml
[[tool.buttress.contracts]]

id = "package-cycles"

type = "acyclic_siblings"

ancestors = ["app"]

depth = 10

skip_descendants = [
    "app.legacy"
]
```

## 12.3 Required validation

Every contract must have:

- A unique ID.
- A registered type.
- Valid required fields.
- Correct property types.
- Valid module expressions.
- Valid references.
- No conflicting configuration.

The loader must identify the exact file and property responsible for an error.

---

# 13. Public Interface Configuration

Define public interfaces separately from module declarations.

Example:

```toml
[[tool.buttress.interfaces]]

id = "authentication-api"

from = [
    "app.authentication"
]

expose = [
    "authenticate",
    "create_token",
    "Token",
    "services.*"
]

visibility = [
    "app.api",
    "app.services"
]

exclusive = true
```

## 13.1 Properties

| Property | Description |
|---|---|
| `id` | Unique interface identifier |
| `from` | Modules to which the interface applies |
| `expose` | Public import patterns |
| `visibility` | Permitted consumers |
| `exclusive` | Require consumers to use the applicable interface exclusively |
| `description` | Interface purpose |
| `owner` | Responsible team |

## 13.2 Pattern matching

`expose` must use documented regular-expression semantics.

The implementation should use a consistent, predictable matching rule against normalized import targets.

Patterns must not silently change meaning based on whether they contain dots or wildcards.

## 13.3 Multiple interfaces

A module may expose multiple interfaces for different consumers.

The effective interface for a particular consumer must be determined by matching rules and visibility configuration.

Ambiguous visibility must result in a validation diagnostic.

---

# 14. External Dependency Configuration

Example:

```toml
[tool.buttress.external]

enabled = true

check_declarations = true

include_optional = true

dependency_files = [
    "pyproject.toml",
    "requirements.txt"
]

exclude = [
    "pytest",
    "coverage"
]
```

## 14.1 Distribution-to-import mappings

Python distribution names and import names are not necessarily identical.

Support explicit mappings:

```toml
[tool.buttress.external.import_mapping]

PIL = "Pillow"

yaml = "PyYAML"

cv2 = "opencv-python"

sklearn = "scikit-learn"
```

These mappings must be validated against installed package metadata where possible.

## 14.2 Per-workspace checking

Dependencies must be validated against the correct workspace's packaging metadata.

Do not use one repository-wide dependency list for every independently packaged project.

---

# 15. Suppression and Ignore Configuration

Buttress must provide both configuration-level and source-level suppression.

## 15.1 Configuration-level ignores

```toml
[[tool.buttress.ignores]]

id = "legacy-database-exception"

contract = "database-isolation"

importer = "app.database.connection"

imported = "app.api.legacy"

reason = "Temporary migration dependency."

expires = "2027-03-31"
```

## 15.2 Properties

| Property | Description |
|---|---|
| `id` | Suppression identifier |
| `contract` | Contract affected |
| `importer` | Importing module expression |
| `imported` | Imported module expression |
| `reason` | Reason for exception |
| `expires` | Optional expiration date |
| `owner` | Responsible person or team |
| `enabled` | Whether suppression is active |

## 15.3 Global suppression settings

```toml
[tool.buttress.suppressions]

unused = "warning"

expired = "error"

unmatched = "warning"

require_reason = true

require_expiry = false
```

Supported alert levels:

- `off`
- `warning`
- `error`

## 15.4 Inline directives

Source-code example:

```python
from app.legacy import adapter  # buttress: ignore[database-isolation] reason="Migration pending" expires="2027-03-31"
```

Support:

- Contract-specific suppression.
- Rule-specific suppression.
- Reasons.
- Expiry dates.
- Unused suppression detection.
- Expired suppression reporting.

The configuration-level and inline suppression systems must use the same underlying suppression evaluator.

---

# 16. Baseline Configuration

Example:

```toml
[tool.buttress.baseline]

enabled = true

path = ".buttress/baseline.json"

mode = "new_violations"

include_suppressed = false
```

Supported modes:

- `disabled`
- `new_violations`
- `compare_all`

Requirements:

- Store stable finding fingerprints.
- Preserve contract identities.
- Detect newly introduced violations.
- Detect resolved violations.
- Identify stale baseline entries.
- Support multiple workspaces.
- Keep baseline contents inspectable.
- Require deliberate updates.

Baseline entries must never be silently deleted when a contract is renamed or removed.

---

# 17. Severity and Enforcement Configuration

## 17.1 Global severity settings

```toml
[tool.buttress.rules]

unresolved_imports = "warning"

ambiguous_imports = "error"

unclassified_modules = "warning"

unused_ignore_directives = "warning"

expired_ignores = "error"

deprecated_dependencies = "warning"

analysis_incomplete = "error"
```

## 17.2 Severity values

| Severity | Meaning |
|---|---|
| `error` | Critical policy violation |
| `warning` | Important issue requiring attention |
| `info` | Informational architectural observation |

Each contract may define its own default severity.

Global settings should establish defaults for shared diagnostic categories.

## 17.3 CI failure threshold

```toml
[tool.buttress.ci]

fail_on = "error"

fail_on_incomplete_analysis = true
```

Possible `fail_on` values:

- `error`
- `warning`
- `info`
- `never`

`never` only changes the CLI exit policy. It does not remove findings from reports.

---

# 18. Cache Configuration

Example:

```toml
[tool.buttress.cache]

enabled = true

directory = ".buttress/cache"

backend = "sqlite"

max_size_mb = 1024

verify_integrity = true

lock_timeout_seconds = 30
```

Requirements:

- Persistent source-analysis caching.
- Graph caching.
- Cache invalidation.
- Schema versioning.
- Safe concurrent access.
- Atomic updates.
- Cache verification.
- Manual cache maintenance.
- Configurable size limits.

Cache configuration must not be mixed with contract semantics.

---

# 19. Reporting Configuration

Example:

```toml
[tool.buttress.reporting]

default_format = "terminal"

show_guidance = true

show_import_locations = true

show_dependency_chains = true

max_findings = 50

group_by = "contract"

sort_by = "severity"
```

Supported grouping:

- Contract.
- Module.
- Workspace.
- Severity.
- Source file.

Machine-readable formats must remain independent of terminal presentation settings.

## SARIF configuration

```toml
[tool.buttress.reporting.sarif]

version = "2.1.0"

include_related_locations = true

include_guidance = true
```

The SARIF implementation must conform to the supported schema version.

---

# 20. Test Impact Configuration

Example:

```toml
[tool.buttress.tests]

enabled = true

test_roots = [
    "tests"
]

patterns = [
    "test_*.py",
    "*_test.py"
]

conservative = true

fallback_to_all = true

pytest_args = []
```

## 20.1 Configurable behaviour

Support:

- Test roots.
- Test filename patterns.
- Shared fixture directories.
- Base Git revision.
- Head Git revision.
- Conservative test selection.
- Full-suite fallback.
- Pytest integration.
- Test selection explanations.

## 20.2 Safety

The configuration must never encourage unsafe test omission.

Incomplete dependency analysis should lead to a broader test selection, not unjustified skipping.

---

# 21. Domain Configuration

Large engineering teams may not want one central configuration file containing every module declaration.

Buttress must support domain-specific configuration.

## Root configuration

```toml
[tool.buttress.domains]

files = [
    "packages/payments/buttress.domain.toml",
    "packages/authentication/buttress.domain.toml",
    "packages/inventory/buttress.domain.toml"
]

auto_discover = false
```

## Domain file

Example: `packages/payments/buttress.domain.toml`

```toml
[domain]

name = "payments"

module_prefix = "app.payments"

owner = "payments-team"

[[domain.modules]]

path = "api"

depends_on = [
    "app.payments.services"
]

[[domain.modules]]

path = "services"

depends_on = [
    "app.shared"
]
```

## 21.1 Domain responsibilities

Domain files should contain:

- Local module declarations.
- Local interfaces.
- Module ownership.
- Domain-specific contracts where explicitly permitted.
- Local dependency declarations.
- Domain descriptions.

## 21.2 Cross-domain relationships

References to other domains must use unambiguous canonical module identities.

A domain's local paths may use its configured `module_prefix`.

Shared root-level hard restrictions must not be silently weakened by a domain configuration.

## 21.3 Validation

Detect:

- Duplicate module ownership.
- Conflicting module declarations.
- Invalid module prefixes.
- Missing domain files.
- Invalid cross-domain references.
- Circular configuration references.
- Conflicting interface policies.

Domain configuration must be evaluated as part of one repository-wide effective configuration.

---

# 22. Include and Configuration Composition

Allow explicit configuration composition.

Example:

```toml
[tool.buttress]

include = [
    "config/contracts.toml",
    "config/workspaces.toml",
    "config/enterprise.toml"
]
```

Requirements:

- Explicit include declarations.
- Relative path resolution.
- Deterministic loading.
- Detection of include cycles.
- Duplicate identifier detection.
- Source-file tracking for every configuration entry.
- Clear diagnostics for missing included files.

Do not support arbitrary remote configuration loading.

Do not allow included files to silently overwrite critical project-wide restrictions.

## 22.1 Configuration precedence

Recommended order:

1. Built-in defaults.
2. Root project configuration.
3. Explicitly included configuration files.
4. Domain-specific declarations within their authorized scope.
5. Explicit command-line analysis overrides.

Domain files should add or refine configurations within their ownership boundaries.

They must not override non-overridable root security or architecture restrictions.

Command-line overrides must not permanently modify configuration unless a separate editing command explicitly performs that operation.

---

# 23. Configuration Profiles

Support named profiles for projects with different analysis requirements.

Example:

```toml
[tool.buttress.profiles.development]

strict_analysis = false

[tool.buttress.profiles.ci]

strict_analysis = true

fail_on = "error"

[tool.buttress.profiles.enterprise]

strict_analysis = true

fail_on = "warning"
```

Select a profile:

```bash
buttress check --profile ci
```

Profiles may change approved analysis and reporting settings.

They must not be able to silently remove mandatory hard-deny policies.

Profile inheritance, where supported, must have explicit rules and cycle validation.

---

# 24. Plugin Configuration

Example:

```toml
[tool.buttress.plugins]

enabled = [
    "company_architecture"
]
```

Plugin-specific configuration:

```toml
[tool.buttress.plugin.company_architecture]

enabled = true

strict = true
```

Requirements:

- Explicit plugin enablement.
- Entry-point-based discovery.
- Plugin version compatibility.
- Extension API compatibility.
- Configuration validation.
- Clear loading failures.
- No implicit execution of repository-local Python modules.

Plugins must use supported extension interfaces.

---

# 25. Configuration Validation Architecture

Configuration validation must happen before contract evaluation.

Validation must have multiple stages.

## 25.1 Syntax validation

Check:

- Invalid TOML.
- Duplicate keys.
- Invalid table declarations.
- Invalid data types.
- Incorrect array structures.

## 25.2 Schema validation

Check:

- Unknown properties.
- Missing required fields.
- Invalid enumerations.
- Incorrect nested structures.
- Incorrect value types.

## 25.3 Semantic validation

Check:

- Duplicate contract IDs.
- Duplicate module definitions.
- Conflicting module patterns.
- Conflicting dependency rules.
- Invalid layer assignments.
- Invalid interface references.
- Invalid workspace references.
- Missing source roots.
- Invalid path expressions.
- Unreachable or invalid configuration entries.
- Circular configuration includes.

## 25.4 Project-aware validation

After source discovery, validate:

- Referenced modules exist.
- Module patterns match expected modules.
- Source roots map correctly.
- Workspaces have valid boundaries.
- Namespace packages resolve correctly.
- External dependency declarations can be inspected.
- Ignore expressions apply to valid relationships.

Not every project-aware warning should necessarily be fatal.

The severity must be configurable.

## 25.5 Error example

```text
Buttress Configuration Error

File:
  pyproject.toml

Section:
  tool.buttress.contracts[2]

Problem:
  The module 'app.database' does not exist.

Property:
  source_modules

Possible explanations:
  - The module path is incorrect.
  - The source root is missing.
  - The package is excluded from discovery.

No architecture checks were executed.
```

## 25.6 JSON Schema

Generate an official JSON Schema for the configuration format.

Requirements:

- Schema generated from authoritative typed models.
- Schema versioning.
- Editor autocompletion.
- Validation compatibility.
- Documentation of supported fields.
- Automated tests ensuring schema/model consistency.

---

# 26. Configuration Migration

Buttress should provide migration assistance for developers moving from existing tools.

## 26.1 Import Linter migration

Support an explicit migration workflow.

Potential command:

```bash
buttress config migrate --from import-linter
```

It should recognize supported configuration options and contract types.

Map:

- Root packages.
- External package inclusion.
- Type-checking import configuration.
- Forbidden contracts.
- Protected contracts.
- Layers contracts.
- Independence contracts.
- Acyclic siblings contracts.
- Ignore rules.
- Shared contract guidance.

Unsupported or ambiguous settings must be reported.

Do not silently discard fields.

## 26.2 Tach migration

Potential command:

```bash
buttress config migrate --from tach
```

Map:

- Module declarations.
- Explicit dependencies.
- Forbidden dependencies.
- Visibility.
- Utility modules.
- Unchecked modules.
- Interfaces.
- Layers.
- Source roots.
- External settings.
- Root-module policies.
- Deprecations.
- Suppressions.
- Workspace configuration.

Migration must preserve semantics where possible.

Any behaviour that cannot be mapped exactly must produce a migration warning and require review.

## 26.3 Safe migration

Migration must:

- Read the original configuration.
- Generate a proposed Buttress configuration.
- Validate the proposed output.
- Display a diff.
- Preserve original files.
- Write only after explicit confirmation.
- Record unsupported configurations.

---

# 27. Configuration Versioning and Compatibility

## 27.1 Schema version

Every configuration must declare:

```toml
schema_version = 1
```

## 27.2 Compatibility policy

- Backward-compatible additions should not break valid configurations.
- Deprecated fields must emit migration warnings.
- Breaking schema changes must increment the schema version.
- Unknown future schema versions must fail safely.
- Migration must be explicit for destructive changes.
- Old configuration files must never be silently rewritten.

## 27.3 Configuration migration

Provide a documented migration mechanism when a new schema version changes existing configuration semantics.

All migrations must be tested against stored configuration fixtures.

---

# 28. Environment Variables and Determinism

Buttress should avoid hidden configuration behaviour.

By default:

- Do not expand arbitrary environment-variable expressions in configuration.
- Do not read undeclared external configuration files.
- Do not make network requests to resolve local policies.
- Do not depend on the current user's personal environment to determine architecture rules.
- Do not change project configuration automatically during checks.

Allow explicitly documented environment variables for runtime controls such as cache directories or worker counts where useful.

Environment-derived values must be visible in debug/configuration output when they affect analysis.

---

# 29. Complete Example — Small Python Application

This should be the basic configuration suggested by `buttress init`.

```toml
[tool.buttress]

schema_version = 1

source_roots = ["src"]

root_packages = ["app"]

exclude = [
    "build/",
    "dist/",
    "**/__pycache__/"
]

[tool.buttress.analysis]

python_version = "3.12"

type_checking_imports = "separate"

dynamic_imports = "detect"

[tool.buttress.dependencies]

default = "allow"

exact = false

[tool.buttress.cache]

enabled = true

directory = ".buttress/cache"

[[tool.buttress.contracts]]

id = "database-isolation"

name = "Database must not import API"

type = "forbidden"

source_modules = ["app.database"]

forbidden_modules = ["app.api"]

severity = "error"

[[tool.buttress.contracts]]

id = "application-layers"

name = "Application architecture"

type = "layers"

layers = [
    ["app.api"],
    ["app.services"],
    ["app.repositories"],
    ["app.database"]
]
```

The generated configuration must be valid and immediately usable.

---

# 30. Complete Example — Enterprise Monorepository

```toml
[tool.buttress]

schema_version = 1

source_roots = [
    "packages/core/src",
    "packages/payments/src",
    "packages/authentication/src",
    "packages/api/src"
]

exclude = [
    "**/__pycache__/",
    "**/.venv/",
    "**/build/",
    "**/dist/",
    "generated/"
]

include_external_packages = true

respect_gitignore = "if_git_repo"

[tool.buttress.project]

name = "enterprise-platform"

python_version = "3.12"

owner = "platform-engineering"

[tool.buttress.analysis]

type_checking_imports = "separate"

dynamic_imports = "detect"

lazy_imports = "include"

include_tests = false

strict_resolution = true

[tool.buttress.dependencies]

default = "deny"

exact = true

forbid_circular_dependencies = true

root_module = "forbid"

[tool.buttress.layers.responsibility]

order = [
    "api",
    "application",
    "domain",
    "infrastructure"
]

closed = ["application"]

explicit_dependencies = true

[tool.buttress.layers.stability]

order = [
    "stable",
    "internal",
    "experimental"
]

[tool.buttress.external]

enabled = true

check_declarations = true

include_optional = true

[tool.buttress.external.import_mapping]

PIL = "Pillow"

yaml = "PyYAML"

[[tool.buttress.workspaces]]

name = "core"

root = "packages/core"

source_roots = ["src"]

root_packages = ["core"]

[[tool.buttress.workspaces]]

name = "payments"

root = "packages/payments"

source_roots = ["src"]

root_packages = ["payments"]

[[tool.buttress.workspaces]]

name = "authentication"

root = "packages/authentication"

source_roots = ["src"]

root_packages = ["authentication"]

[[tool.buttress.workspaces]]

name = "api"

root = "packages/api"

source_roots = ["src"]

root_packages = ["api"]

[[tool.buttress.modules]]

path = "core"

depends_on = []

layers = {
    responsibility = "infrastructure",
    stability = "stable"
}

utility = true

[[tool.buttress.modules]]

path = "payments"

depends_on = [
    "core",
    "authentication"
]

cannot_depend_on = [
    "api"
]

layers = {
    responsibility = "application",
    stability = "stable"
}

owner = "payments-team"

[[tool.buttress.modules]]

path = "authentication"

depends_on = [
    "core"
]

layers = {
    responsibility = "domain",
    stability = "stable"
}

owner = "identity-team"

[[tool.buttress.modules]]

path = "api"

depends_on = [
    "payments",
    "authentication",
    "core"
]

layers = {
    responsibility = "api",
    stability = "stable"
}

owner = "platform-team"

[[tool.buttress.interfaces]]

id = "authentication-public-api"

from = ["authentication"]

expose = [
    "authenticate",
    "create_token",
    "Token"
]

visibility = [
    "api",
    "payments"
]

exclusive = true

[[tool.buttress.contracts]]

id = "payments-no-api"

type = "forbidden"

source_modules = ["payments"]

forbidden_modules = ["api"]

severity = "error"

rationale = "Business domain code must not depend on presentation entry points."

[[tool.buttress.contracts]]

id = "domain-independence"

type = "independence"

modules = [
    "payments",
    "authentication"
]

severity = "error"

[[tool.buttress.contracts]]

id = "platform-cycles"

type = "acyclic_siblings"

ancestors = ["core"]

depth = 10

[tool.buttress.suppressions]

unused = "warning"

expired = "error"

require_reason = true

require_expiry = true

[tool.buttress.baseline]

enabled = true

path = ".buttress/baseline.json"

mode = "new_violations"

[tool.buttress.cache]

enabled = true

backend = "sqlite"

directory = ".buttress/cache"

[tool.buttress.reporting]

default_format = "terminal"

show_guidance = true

show_dependency_chains = true

max_findings = 100

[tool.buttress.ci]

fail_on = "error"

fail_on_incomplete_analysis = true
```

This is a reference configuration illustrating the intended schema. Before implementation, its semantics must be validated as a complete configuration fixture, especially layer assignments, namespace identity, module matching and workspace-relative paths.

---

# 31. Configuration Testing Requirements

Configuration is part of the product's public API and must receive extensive testing.

## Unit testing

Test:

- TOML parsing.
- Schema validation.
- Defaults.
- Required fields.
- Optional fields.
- Unknown keys.
- Nested structures.
- Pattern validation.
- Path normalization.
- Configuration precedence.

## Integration testing

Test:

- `pyproject.toml` discovery.
- `buttress.toml` discovery.
- Explicit configuration paths.
- Multiple workspaces.
- Included configurations.
- Domain files.
- Conflicting declarations.
- Cross-workspace references.
- Project-aware module validation.

## Regression testing

Maintain fixtures for:

- Import Linter-style configuration.
- Tach-style module declarations.
- Enterprise configuration.
- Invalid TOML.
- Invalid policies.
- Stale module declarations.
- Namespace packages.
- Strict and permissive dependency policies.

## Schema testing

Verify that:

- Generated JSON Schema accepts valid examples.
- Invalid examples are rejected.
- Schema definitions match the actual implementation.
- Schema versions are tested.

## Migration testing

Every supported migration path must have real input and expected-output fixtures.

---

# 32. Configuration Definition of Done

The configuration system is considered complete when:

1. TOML is fully supported.
2. Both primary configuration locations work.
3. Configuration discovery is deterministic.
4. Source roots and root packages are correctly resolved.
5. Multiple workspaces work.
6. Domain configuration works.
7. Modules and module patterns work.
8. All contract types have validated configuration schemas.
9. Public interfaces work.
10. Layer dimensions work.
11. External dependency settings work.
12. Suppressions work.
13. Baselines work.
14. Cache settings work.
15. Reporting settings work.
16. CI settings work.
17. Configuration precedence is documented.
18. Schema generation works.
19. Migration assistance works for supported competitor configurations.
20. All invalid or ambiguous configurations produce actionable diagnostics.

---

# 33. Final Configuration Principle

Buttress configuration must describe the developer's intended architecture, not merely mirror the current import graph.

There is a fundamental difference between:

- An import that currently exists.
- A dependency that is permitted.
- A dependency that is architecturally intended.

Buttress must preserve these distinctions.

**Configuration must be expressive enough for enterprise architecture, predictable enough for automation and simple enough for developers to maintain.**

---

# 34. Official References

## Import Linter

- Configuration: https://import-linter.readthedocs.io/en/stable/get_started/configure/
- Forbidden contracts: https://import-linter.readthedocs.io/en/stable/contract_types/forbidden/
- Protected contracts: https://import-linter.readthedocs.io/en/stable/contract_types/protected/
- Layers: https://import-linter.readthedocs.io/en/stable/contract_types/layers/
- Independence: https://import-linter.readthedocs.io/en/stable/contract_types/independence/
- Acyclic siblings: https://import-linter.readthedocs.io/en/stable/contract_types/acyclic_siblings/
- Custom contracts: https://import-linter.readthedocs.io/en/stable/custom_contract_types/

## Tach

- Configuration: https://docs.gauge.sh/usage/configuration/
- Interfaces: https://docs.gauge.sh/usage/interfaces/
- Layers: https://docs.gauge.sh/usage/layers/
- Deprecation: https://docs.gauge.sh/usage/deprecate/
- Unchecked modules: https://docs.gauge.sh/usage/unchecked-modules/