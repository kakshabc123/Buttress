# Buttress — Contract and Policy Engine Specification

**Product:** Buttress  
**Document:** Contracts and Architectural Policies  
**Stage:** Stage 1 — Complete Core Engine  
**Configuration:** TOML  
**Execution:** CLI and Python API  
**Purpose:** Define, validate and enforce architectural boundaries in Python projects.

---

# 1. Introduction

The contract engine is one of the most important components of Buttress.

It defines how developers express their intended architecture and how Buttress determines whether the actual dependency graph follows that architecture.

A contract describes a relationship or restriction that must be enforced between modules, packages, external dependencies or architectural layers.

Buttress must combine:

- Import Linter's five built-in contract types.
- Tach's explicit dependency declarations.
- Tach's public-interface system.
- Tach's module visibility restrictions.
- Tach's utility and unchecked module behaviour.
- Tach's layered architecture enforcement.
- Dependency deprecation.
- Community-requested contract capabilities.
- Additional enterprise-oriented architectural policies.

The contract engine must be extensible, deterministic, independently testable and efficient on large dependency graphs.

## 1.1 Design principles

1. All contracts use one common execution interface.
2. All contracts operate on the same normalized dependency graph.
3. Contracts must not implement independent import discovery.
4. Contracts must not duplicate shared dependency traversal algorithms.
5. All violations use one normalized finding model.
6. Contract configuration must be validated before execution.
7. Policy precedence must be deterministic.
8. Conflicting policies must produce clear diagnostics.
9. Every violation must be traceable to actual import relationships.
10. Custom contracts must not require modifications to the core engine.

---

# 2. Contract Terminology

The following concepts must remain distinct.

| Term | Meaning |
|---|---|
| Contract | A named architectural requirement |
| Policy | A rule governing an import or dependency relationship |
| Module | A Python module or configured module group |
| Package | A Python package containing modules and subpackages |
| Dependency | A directed relationship from an importing module to an imported module |
| Import site | The actual source-code statement creating an import relationship |
| Interface | An explicitly exposed public portion of a module |
| Layer | An architectural position in an ordered hierarchy |
| Dimension | An independent architectural classification |
| Suppression | An intentional exception to an otherwise applicable finding |
| Baseline | A recorded set of pre-existing findings |
| Finding | A structured result describing a policy violation |
| Contract evaluator | The implementation responsible for evaluating a particular contract type |

A contract must not be confused with an individual import.

A contract may evaluate thousands of imports across an entire repository.

Likewise, an import may be evaluated by several contracts simultaneously.

---

# 3. Contract Taxonomy

Buttress must support the following contract and policy categories.

## 3.1 Import Linter contracts

| Contract | Purpose |
|---|---|
| `forbidden` | Prevent specified modules from depending on specified modules |
| `protected` | Restrict which modules can directly import protected modules |
| `layers` | Enforce ordered architectural dependencies |
| `independence` | Prevent specified modules from depending on each other |
| `acyclic_siblings` | Prevent cycles between sibling packages or modules |

## 3.2 Tach-compatible policies

| Policy | Purpose |
|---|---|
| Explicit dependencies | Restrict modules to declared dependencies |
| Forbidden dependencies | Prohibit selected dependency relationships |
| Module visibility | Restrict which modules can import another module |
| Public interfaces | Restrict which symbols or submodules are exposed |
| Utility modules | Allow selected shared modules to be consumed without individual dependency declarations |
| Unchecked modules | Gradually adopt architectural enforcement |
| Closed layers | Prevent bypassing intermediate architectural layers |
| Explicit layer dependencies | Require explicit declarations even where the layer hierarchy permits a dependency |
| Deprecated dependencies | Allow existing relationships temporarily while warning about their removal |

## 3.3 Additional Buttress policies

| Policy | Purpose |
|---|---|
| External dependency policy | Control which third-party packages modules may import |
| Type-aware dependency policy | Distinguish type-only dependencies from runtime dependencies |
| Multi-dimensional layers | Enforce multiple independent architectural dimensions |
| Circular dependency policy | Enforce graph-wide acyclic requirements |
| Module coverage policy | Require relevant modules to have explicit architectural definitions |
| Dependency declaration policy | Detect undeclared and unused dependencies |
| Architecture drift policy | Detect newly introduced prohibited dependencies between revisions |
| Custom policies | Allow additional architecture rules through plugins |

---

# 4. Shared Contract Configuration

Every contract must use a common metadata structure.

Conceptual TOML structure:

```toml
[[tool.buttress.contracts]]
id = "database-isolation"
name = "Database Isolation"
type = "forbidden"

enabled = true
severity = "error"

description = "Prevent database modules from depending on API modules."

rationale = "Database code must remain independent of presentation and HTTP concerns."

guidance = "Move shared functionality into the service or domain layer."

tags = ["architecture", "database"]

owner = "backend-platform"
```

## 4.1 Required fields

| Field | Type | Description |
|---|---|---|
| `id` | String | Globally unique contract identifier |
| `type` | String | Registered contract type |

## 4.2 Optional fields

| Field | Type | Description |
|---|---|---|
| `name` | String | Human-readable contract name |
| `enabled` | Boolean | Whether the contract should execute |
| `severity` | String | Default finding severity |
| `description` | String | Contract description |
| `rationale` | String | Architectural reasoning |
| `guidance` | String | Remediation guidance |
| `tags` | Array | Classification and filtering |
| `owner` | String | Responsible team or owner |
| `workspace` | String or array | Applicable workspace |
| `metadata` | Table | Additional documented metadata |

## 4.3 Contract identifiers

IDs must:

- Be unique across loaded configuration.
- Remain stable across contract renaming.
- Use a documented character set.
- Be suitable for JSON, SARIF and baseline references.

Changing a display name must not change the contract identity.

Renaming or replacing a contract ID must be treated as a configuration migration.

## 4.4 Contract execution status

Each contract execution must produce one of:

- `passed`
- `failed`
- `skipped`
- `error`
- `incomplete`

A skipped contract must have a reason.

An error or incomplete contract must never be displayed as passed.

---

# 5. Module Expression System

All contracts must use the same module-expression engine.

This is essential for consistency.

## 5.1 Exact module matching

```text
app.database
app.authentication
app.services.orders
```

These match their explicitly selected modules.

## 5.2 Wildcard matching

Buttress must support predictable patterns.

Proposed semantics:

| Pattern | Meaning |
|---|---|
| `app.database` | Exact module |
| `app.*` | One module segment below `app` |
| `app.**` | Any descendant module below `app` |
| `app.services.*` | Direct children of services |
| `app.services.**` | All descendants of services |
| `*.database` | Matching one-level module prefixes where applicable |

Use one shared implementation for every contract.

## 5.3 Package expansion

Contracts must be able to distinguish between a specific Python module and a package whose descendants are included.

An `as_packages`-style option must be supported where applicable.

For compatibility:

```toml
as_packages = true
```

means the selected module expressions apply to package descendants.

Setting it to `false` restricts the matching to the explicitly selected module identities.

## 5.4 Matching precedence

For overlapping declarations:

1. Exact module definitions have higher priority than broad patterns.
2. More specific expressions have higher priority than less specific expressions.
3. Equal-priority contradictory declarations must produce an ambiguity error.
4. Explicit hard-deny policies always take precedence over ordinary allowed-dependency declarations.

File ordering must not be used as an undocumented policy-precedence mechanism.

---

# 6. Contract 1 — Forbidden

**Origin:** Import Linter  
**Identifier:** `forbidden`  
**Priority:** Critical

## Purpose

Prevent one group of modules from depending on another group.

Example:

The database layer must never depend on the API layer.

## Configuration

```toml
[[tool.buttress.contracts]]
id = "database-isolation"
name = "Database cannot depend on API"
type = "forbidden"

source_modules = ["app.database"]
forbidden_modules = ["app.api"]

as_packages = true
allow_indirect_imports = false

severity = "error"
```

## Required functionality

- Multiple source modules.
- Multiple forbidden modules.
- Exact module matching.
- Wildcard matching.
- Package descendants.
- Direct dependency detection.
- Indirect dependency detection.
- Cross-package dependency detection.
- External package restrictions.
- Import-chain explanations.
- Ignore expressions.
- Scope validation.
- File-level locations.
- Severity configuration.
- Custom guidance.

## Direct import violation

```python
# app/database/connection.py

from app.api.routes import router
```

This must fail.

## Indirect dependency violation

```text
app.database.connection
    |
app.services.orders
    |
app.api.authentication
```

This must also fail under the default configuration.

The database module indirectly depends on the prohibited API module.

## `allow_indirect_imports`

Support an equivalent of Import Linter's option.

When enabled:

- Direct imports into the forbidden target remain prohibited.
- Indirect reachability through other modules is not itself sufficient to fail the contract.

The distinction must be documented because teams may intentionally restrict only direct coupling.

## Overlapping modules

Support overlapping source and target patterns.

For example, a contract may prohibit modules within a package from importing selected descendants of the same package.

Matching semantics must be deterministic and covered by tests.

## Findings

Report:

- Importing module.
- Forbidden target module.
- Import source location.
- Direct or indirect relationship.
- Complete dependency chain.
- Contract identity.
- Severity.
- Policy rationale.
- Remediation guidance.

---

# 7. Contract 2 — Protected

**Origin:** Import Linter  
**Identifier:** `protected`  
**Priority:** Critical

## Purpose

Restrict which modules may directly import a protected module or package.

Example:

Only authentication internals should import the private token implementation.

## Configuration

```toml
[[tool.buttress.contracts]]
id = "protected-token-storage"
name = "Token storage protection"
type = "protected"

protected_modules = [
    "app.authentication.internal.token_storage"
]

allowed_importers = [
    "app.authentication"
]

as_packages = true

severity = "error"
```

## Required functionality

- Multiple protected modules.
- Multiple allowed importers.
- Exact module matching.
- Wildcard matching.
- Package descendants.
- External protected dependencies where supported.
- Ignore expressions.
- Source-level diagnostics.
- Importer validation.
- Detailed findings.

## Important semantics

The protected contract must retain Import Linter's direct-import meaning.

It is not identical to a general transitive `forbidden` contract.

For example:

```text
app.api
    -> app.authentication.public_api
        -> app.authentication.internal.token_storage
```

The public module may internally use the protected implementation.

The protected contract primarily controls which modules directly import it.

If teams want to prohibit all indirect dependency paths, they should use a `forbidden` contract or the appropriate explicit policy.

Buttress must not unintentionally make the protected contract stricter or weaker than its documented semantics.

---

# 8. Contract 3 — Layers

**Origin:** Import Linter and Tach  
**Identifier:** `layers`  
**Priority:** Critical

## Purpose

Enforce an ordered architecture.

Higher layers may depend on lower layers, but lower layers must not depend on higher layers.

## Basic configuration

```toml
[tool.buttress.layers.application]
order = [
    "api",
    "services",
    "repositories",
    "database"
]

[[tool.buttress.modules]]
path = "app.api"
layer = "application.api"

[[tool.buttress.modules]]
path = "app.services"
layer = "application.services"

[[tool.buttress.modules]]
path = "app.repositories"
layer = "application.repositories"

[[tool.buttress.modules]]
path = "app.database"
layer = "application.database"
```

## Required functionality

- Ordered layers.
- Multiple modules per layer.
- Higher-to-lower dependency direction.
- Direct and indirect violation detection.
- Package descendants.
- Optional layers.
- Layer containers.
- Exhaustive layer definitions.
- Independent siblings.
- Closed layers.
- Explicit layer dependencies.
- Wildcard module assignment.
- Cross-workspace layers.
- Multi-dimensional layers.
- Layer validation.

## Dependency direction

Given:

```text
API
 |
Services
 |
Repositories
 |
Database
```

Valid:

```text
API -> Services
API -> Repositories
Services -> Database
Repositories -> Database
```

Invalid:

```text
Database -> API
Database -> Services
Repositories -> API
```

## Optional layers

Support optional layers that may not exist in every project or workspace.

A missing optional layer must not cause failure merely because it is absent.

A missing required layer must produce a configuration or contract failure.

## Containers

Support reusable layer patterns within multiple packages.

Example:

```toml
[[tool.buttress.contracts]]
id = "domain-layering"
type = "layers"

layers = [
    "api",
    "(services)",
    "domain"
]

containers = [
    "app.orders",
    "app.payments",
    "app.customers"
]
```

Each container receives its own independent layered architecture.

Dependencies between different containers must follow separately configured policies.

## Exhaustive mode

```toml
exhaustive = true

exhaustive_ignores = [
    "app.orders.migrations"
]
```

This checks that relevant modules are represented by the configured architecture.

New unclassified modules must not silently remain outside the intended architecture.

## Multi-item layers

Allow several modules to form the same architectural layer.

For example:

```toml
layers = [
    ["app.api"],
    ["app.billing", "app.inventory", "app.orders"],
    ["app.database"]
]
```

All modules in the middle layer may depend on the lower layer, but must not violate their configured sibling-independence policy.

The configuration must not interpret multiple modules at one level as automatically dependent on one another.

## Closed layers

Support Tach-compatible closed layers.

Example:

```toml
[tool.buttress.layers.application]
order = ["ui", "commands", "core"]

closed = ["commands"]
```

A closed intermediate layer prevents higher layers from bypassing it to access lower layers.

## Explicit layer dependencies

```toml
[tool.buttress.layers.application]
explicit_dependencies = true
```

When enabled, allowed cross-layer dependencies must also be explicitly declared in module dependency configuration.

This provides complete visibility of dependency relationships.

## Multi-dimensional layers

A module can participate in several independent architectural dimensions.

Example:

```toml
[tool.buttress.layers.responsibility]
order = ["api", "application", "domain", "infrastructure"]

[tool.buttress.layers.stability]
order = ["stable", "internal", "experimental"]

[tool.buttress.layers.security]
order = ["trusted", "restricted"]
```

Modules can receive assignments in all applicable dimensions.

Each dimension must have independent ordering and validation.

---

# 9. Contract 4 — Independence

**Origin:** Import Linter  
**Identifier:** `independence`  
**Priority:** High

## Purpose

Ensure selected modules remain independent.

Example:

```toml
[[tool.buttress.contracts]]
id = "business-domains-independent"
name = "Business domain independence"
type = "independence"

modules = [
    "app.payments",
    "app.notifications",
    "app.inventory"
]
```

None of these modules may depend directly or indirectly on another member of the configured independent group.

## Required behaviour

- Detect dependencies in both directions.
- Detect indirect dependencies.
- Support package descendants.
- Support wildcard expressions.
- Support multiple groups.
- Support scoped ignore expressions.
- Report import chains.
- Identify which two architectural members have become coupled.
- Support external relationships where configured.

A module outside the configured group may be a shared dependency if the architecture permits it.

Independence means the configured members must not depend on each other; it does not necessarily prohibit all members from depending on shared infrastructure.

---

# 10. Contract 5 — Acyclic Siblings

**Origin:** Import Linter  
**Identifier:** `acyclic_siblings`  
**Priority:** High

## Purpose

Prevent circular dependencies between sibling modules or packages.

## Configuration

```toml
[[tool.buttress.contracts]]
id = "package-siblings-acyclic"
name = "Sibling packages must remain acyclic"
type = "acyclic_siblings"

ancestors = [
    "app"
]

depth = 10

skip_descendants = [
    "app.legacy"
]
```

## Required functionality

- One or more ancestor packages.
- Recursive sibling analysis.
- Configurable depth.
- Skipped descendants.
- Package descendant dependencies.
- Circular dependency discovery.
- Strongly connected components.
- Import-chain diagnostics.
- Relevant cycle-breaking dependencies.
- Scoped ignores.

The default depth must preserve Import Linter's documented behaviour of 10.

A depth of zero analyses siblings directly beneath the configured ancestor without descending into subsequent sibling groups.

Deeper imports must still contribute to dependency relationships between the siblings being evaluated.

`skip_descendants` prevents recursive evaluation of selected descendants. It must not silently remove their imports from dependency analysis.

---

# 11. Contract 6 — Explicit Dependencies

**Origin:** Tach  
**Identifier:** `dependencies`  
**Priority:** Critical

## Purpose

Require modules to explicitly declare the other modules they may import.

This contract introduces a declaration-based architecture model alongside Import Linter's relationship-based contracts.

## Configuration

```toml
[[tool.buttress.modules]]
path = "app.api"

depends_on = [
    "app.services",
    "app.schemas"
]

cannot_depend_on = [
    "app.database",
    "app.internal"
]

[[tool.buttress.modules]]
path = "app.services"

depends_on = [
    "app.repositories",
    "app.domain"
]
```

## Required functionality

- Explicit allowed dependencies.
- Explicit forbidden dependencies.
- Exact module matching.
- Wildcard dependencies.
- Package-level rules.
- Multiple dependency groups.
- Per-module configuration.
- Shared configuration.
- Detect undeclared imports.
- Detect indirect dependency violations.
- Detect unused declarations in exact mode.
- Provide import-chain explanations.
- Support utility modules.
- Support unchecked modules.
- Support deprecated relationships.

## `depends_on`

Defines which modules a configured module may depend upon.

It must support:

- Exact paths.
- Wildcard paths.
- Package descendants.
- Structured dependency metadata.

## `cannot_depend_on`

Explicitly prohibits a dependency.

This must take precedence over `depends_on`.

## Strict and permissive defaults

Support configurable dependency policies.

```toml
[tool.buttress.dependencies]
default = "allow"
exact = false
```

Modes:

- `allow`: Modules without an explicit allow-list are permissive.
- `deny`: Modules must declare allowed dependencies.
- `explicit`: Enforce explicit declarations according to the configured module model.

The default must be clearly documented.

Strict projects should use `deny` or `explicit`.

## Exact dependency checking

When enabled, a declared dependency that is not used must be reported.

This prevents stale dependency declarations from accumulating indefinitely.

---

# 12. Contract 7 — Public Interfaces

**Origin:** Tach and Import Linter community request #379  
**Identifier:** `public_interface`  
**Priority:** Critical

## Purpose

Restrict imports to explicitly exposed public symbols or submodules.

Example:

```toml
[[tool.buttress.interfaces]]
id = "authentication-public-api"

from = ["app.authentication"]

expose = [
    "authenticate",
    "create_token",
    "Token"
]
```

Other modules may use only the specified public surface.

## Required functionality

- Public symbol declarations.
- Public submodule declarations.
- Pattern-based exposure.
- Multiple interfaces per module.
- Interface visibility.
- Exclusive interfaces.
- Package facade support.
- `__all__` awareness where statically available.
- Re-export handling.
- Internal implementation detection.
- Cross-workspace interfaces.
- Source-level findings.

## `expose`

Defines which imported symbols or modules are publicly available.

## `from`

Defines the modules to which the interface applies.

## `visibility`

Defines consumers allowed to use the interface.

## `exclusive`

When enabled with visibility restrictions, requires matching consumers to access the module only through the specified interface.

## Multiple matching interfaces

A module may match multiple interface declarations.

Buttress must use the documented rule that a valid import matching an applicable interface is accepted.

It must not accidentally merge visibility restrictions in a way that exposes unintended symbols.

## Difference from protected contracts

Protected contracts restrict which modules can import a module.

Public-interface contracts restrict what those consumers can import from an accessible module.

Both must be supported independently.

---

# 13. Contract 8 — Module Visibility

**Origin:** Tach  
**Identifier:** `visibility`  
**Priority:** High

## Purpose

Control which modules can import another module directly.

Example:

```toml
[[tool.buttress.modules]]
path = "app.authentication.internal"

visibility = [
    "app.authentication",
    "app.bootstrap"
]
```

Required functionality:

- Allowed importer lists.
- Wildcard matching.
- Package descendant handling.
- Module-level visibility.
- Workspace-aware visibility.
- Visibility violation diagnostics.
- Conflict detection.
- Compatibility with public interfaces.

A module's visibility policy must not be confused with its public interface.

Visibility answers:

**Who can import this module?**

An interface answers:

**What may an approved consumer import?**

---

# 14. Contract 9 — External Dependency Restrictions

**Origin:** Import Linter community request #278, Tach external dependency checking and Buttress extensions  
**Identifier:** `external_dependencies`  
**Priority:** High

## Purpose

Control dependencies on third-party packages.

Example:

```toml
[[tool.buttress.contracts]]
id = "database-no-third-party"
type = "external_dependencies"

source_modules = ["app.database"]

allowed = []
denied = ["*"]
```

Another example:

```toml
[[tool.buttress.contracts]]
id = "approved-api-dependencies"
type = "external_dependencies"

source_modules = ["app.api"]

allowed = [
    "httpx",
    "pydantic",
    "fastapi"
]

denied = []
```

Required functionality:

- First-party versus third-party classification.
- Distribution-to-import-name mapping.
- Allowed external packages.
- Denied external packages.
- Package groups.
- Optional dependency awareness.
- Workspace-specific dependencies.
- Wildcard category policies.
- External dependency reports.
- Missing declarations.
- Unused declared dependencies where reliable.

Policies must distinguish actual imports from installed packages that are merely available in the environment.

---

# 15. Contract 10 — Type-Aware Dependencies

**Origin:** Import Linter community request #384 and Tach #901  
**Identifier:** `type_dependencies`  
**Priority:** High

## Purpose

Control dependencies differently depending on whether they are needed for runtime execution or type checking.

Example:

```toml
[[tool.buttress.contracts]]
id = "typing-boundaries"
type = "type_dependencies"

source_modules = ["app.domain"]

allow_type_only = [
    "app.infrastructure"
]

deny_runtime = [
    "app.infrastructure"
]
```

Required functionality:

- Recognize `TYPE_CHECKING` blocks.
- Distinguish runtime imports.
- Identify type-checking-only imports.
- Analyse annotation relationships where possible.
- Support per-module settings.
- Support per-contract settings.
- Support type-only external dependencies.
- Report unresolved classification.
- Avoid silently converting runtime imports into type-only dependencies.

An import under `TYPE_CHECKING` and an ordinary runtime import used only in a function annotation are separate cases.

Buttress must preserve that distinction.

---

# 16. Contract 11 — Circular Dependencies

**Origin:** Import Linter, Tach and Buttress extensions  
**Identifier:** `circular_dependencies`  
**Priority:** High

## Purpose

Enforce circular-dependency restrictions at configurable scopes.

This provides a graph-wide counterpart to the more specialized `acyclic_siblings` contract.

## Configuration

```toml
[[tool.buttress.contracts]]
id = "global-acyclic"
type = "circular_dependencies"

scope = ["app"]
severity = "error"
```

Required functionality:

- Direct cycle detection.
- Indirect cycle detection.
- Module-level cycles.
- Package-level cycles.
- Workspace-level cycles.
- Strongly connected component analysis.
- Relevant cycle paths.
- Configurable scope.
- Cycle explanation.
- Cycle-breaking suggestions.

Avoid enumerating every possible cycle when strongly connected components and representative paths are enough to identify the architectural problem.

---

# 17. Contract 12 — Dependency Deprecation

**Origin:** Tach  
**Identifier:** `dependency_deprecation`  
**Priority:** High

## Purpose

Permit a dependency temporarily while warning developers that it should be removed.

Example:

```toml
[[tool.buttress.modules]]
path = "app.services"

depends_on = [
    { path = "app.legacy", deprecated = true }
]
```

Optional metadata:

```toml
[[tool.buttress.deprecated_dependencies]]
source = "app.services"
target = "app.legacy"
reason = "Migrate to the new domain service."
remove_by = 2027-06-30
```

Required functionality:

- Allow deprecated dependencies temporarily.
- Report each import using them.
- Provide reasons.
- Support removal dates.
- Support migration guidance.
- Support warning severity.
- Escalate expired dependencies according to policy.
- Allow the relationship to become fully forbidden.

Deprecated does not mean prohibited.

---

# 18. Custom Contract Engine

**Origin:** Import Linter extensibility  
**Priority:** Critical

Buttress must support custom contracts using the same interface as built-in contracts.

## 18.1 Custom contract interface

A custom contract must define:

- Unique contract type.
- Configuration schema.
- Configuration validation.
- Graph evaluation.
- Standard findings.
- Optional remediation guidance.

## 18.2 Registration

Support explicit registration through documented Python packaging entry points or plugin configuration.

Do not automatically execute arbitrary Python files found inside the analysed repository.

## 18.3 Shared capabilities

Custom contracts must be able to reuse:

- Module-expression matching.
- Dependency traversal.
- Graph queries.
- Package descendant matching.
- Import-site metadata.
- Finding construction.
- Severity classification.
- Policy rationale.
- Suppression handling.

## 18.4 Example

A developer should be able to create a contract that prevents database modules from importing network clients without implementing a new scanner.

## 18.5 Contract validation fields

Provide typed reusable field definitions:

- String.
- Boolean.
- Integer.
- Enumeration.
- Module.
- Module expression.
- Import expression.
- List.
- Nested configuration model.
- Optional value.

Validation errors must identify the exact invalid property.

---

# 19. Shared Contract Options

All compatible contracts should support a consistent collection of common fields.

| Option | Description |
|---|---|
| `id` | Stable identifier |
| `name` | Display name |
| `description` | Purpose |
| `enabled` | Whether the rule is evaluated |
| `severity` | Error, warning or informational |
| `rationale` | Architectural reason |
| `guidance` | Remediation guidance |
| `owner` | Responsible team |
| `tags` | Classification |
| `workspace` | Applicable workspace |
| `ignore_imports` | Contract-scoped ignored relationships |
| `unmatched_ignore_imports_alerting` | Unused ignore severity |
| `metadata` | Additional structured metadata |

## 19.1 Ignore expressions

Support a consistent import expression syntax:

```toml
ignore_imports = [
    "app.database.connection -> app.api.legacy"
]
```

Requirements:

- Exact matches.
- Wildcard expressions.
- Contract-specific ignores.
- Validation of importer and imported module.
- Detection of unmatched ignores.
- Detection of out-of-scope ignores.
- Suppression counts.
- Detailed ignore reports.

The shared engine must implement ignore processing.

Do not implement independent ignore mechanisms inside every contract.

## 19.2 Inline suppressions

Support:

```python
from app.legacy import adapter  # buttress: ignore[forbidden] reason="Migration in progress"
```

Allow optional expiry metadata.

Expired or unused suppressions should be reported.

## 19.3 Remediation guidance

Support global and contract-specific guidance.

A finding must be capable of displaying:

- What rule failed.
- Why the rule exists.
- Which import caused the failure.
- How developers should resolve it.

---

# 20. Policy Precedence and Conflict Resolution

Policy precedence must be deterministic.

The following rules govern evaluation.

## 20.1 Hard restrictions

Explicitly denied relationships must override ordinary allowed-dependency declarations.

Example:

```toml
depends_on = ["app.database"]
cannot_depend_on = ["app.database"]
```

The dependency must be rejected.

## 20.2 Layer restrictions

A lower layer must not import a higher layer, even when an ordinary `depends_on` declaration permits the relationship.

The architecture hierarchy is a hard boundary.

## 20.3 Public interfaces

An ordinary permitted dependency does not automatically permit access to every internal symbol.

Public-interface rules must still be evaluated.

## 20.4 Visibility

A module-level visibility restriction must be evaluated independently of ordinary dependency permission.

## 20.5 Utility modules

Utility status may satisfy ordinary explicit-dependency requirements.

It must not bypass:

- Explicit forbidden dependencies.
- Protected contracts.
- Visibility restrictions.
- Public-interface restrictions.
- Layer direction.
- Other mandatory architecture policies.

## 20.6 Unchecked modules

Unchecked modules retain graph visibility.

Their outgoing imports may be exempted from selected module-policy enforcement according to the documented unchecked scope.

Their existence must not be used to hide unrelated violations involving checked modules.

## 20.7 Suppressions

Suppressions affect eligible findings, not the underlying graph.

They must not disable:

- Configuration validation.
- Source parsing.
- Dependency resolution.
- Security validation.
- Analysis-completeness reporting.

## 20.8 Baselines

Baselines change enforcement status of historical findings but do not delete the findings.

New violations must remain distinguishable from accepted historical findings.

## 20.9 Contradictions

Ambiguous or contradictory hard restrictions must be reported during semantic configuration validation.

Buttress must not silently choose whichever rule was declared last.

---

# 21. Contract Evaluation and Performance

All contracts must use shared graph indexes and traversal services.

Requirements:

- Evaluate contracts against immutable graph snapshots.
- Reuse dependency calculations.
- Avoid repeated filesystem access.
- Avoid repeated graph construction.
- Use efficient wildcard matching.
- Support scoped evaluation when safe.
- Support cancellation.
- Cache contract outcomes only when all relevant inputs are captured.
- Record execution timings.
- Return deterministic findings.

Independent contracts may execute concurrently when memory and CPU budgets permit.

Contract evaluation must not mutate the underlying dependency graph.

For large repositories, cycle detection should use graph algorithms such as strongly connected components rather than repeatedly enumerating every possible path.

---

# 22. Normalized Contract Result

Every contract must return the same general result structure.

Conceptual example:

```python
ContractResult(
    contract_id="database-isolation",
    status="failed",
    findings=[...],
    summary={
        "checked": 125,
        "violations": 2,
        "suppressed": 1,
    },
    execution_time=0.42,
    analysis_complete=True,
)
```

Each finding must include, where available:

- Unique finding identity.
- Contract ID.
- Rule ID.
- Source module.
- Target module.
- Import location.
- Source line.
- Import statement.
- Dependency chain.
- Severity.
- Rationale.
- Guidance.
- Suppression status.
- Baseline status.
- Analysis confidence.

The same result structure must be used by:

- CLI.
- Python API.
- JSON.
- SARIF.
- Pytest integration.
- Future frontend.

---

# 23. Contract Acceptance Requirements

A contract is complete only when:

1. Configuration fields are validated.
2. Matching semantics are documented.
3. Direct relationships are handled correctly.
4. Indirect relationships are handled correctly where applicable.
5. Package descendants are handled correctly.
6. Wildcard patterns are handled correctly.
7. Workspace boundaries are respected.
8. Unresolved imports are handled explicitly.
9. Findings contain accurate locations.
10. Ignore rules are validated.
11. Severity is respected.
12. Output is deterministic.
13. Unit tests exist.
14. Integration tests exist.
15. Regression tests exist.
16. Large-graph performance is measured.
17. Documentation contains reproducible examples.
18. The contract works through both CLI and Python API.

---

# 24. Final Contract Engine Requirement

Buttress must provide one cohesive contract engine capable of representing both relationship-based architecture rules and explicit dependency declarations.

Import Linter-style contracts must not be lost when Tach-style module policies are introduced.

Tach-style module policies must not be reduced to simple forbidden-import rules.

Public interfaces, visibility, layers, external dependency restrictions, suppressions, baselines and custom contracts must all remain independent concepts that can work together.

**The contract engine must enforce the architecture developers actually define, explain violations accurately and remain extensible without rewriting the analysis engine.**

---

# 25. Reference Documentation

## Import Linter

- https://import-linter.readthedocs.io/en/stable/contract_types/
- https://import-linter.readthedocs.io/en/stable/contract_types/forbidden/
- https://import-linter.readthedocs.io/en/stable/contract_types/protected/
- https://import-linter.readthedocs.io/en/stable/contract_types/layers/
- https://import-linter.readthedocs.io/en/stable/contract_types/independence/
- https://import-linter.readthedocs.io/en/stable/contract_types/acyclic_siblings/
- https://import-linter.readthedocs.io/en/stable/custom_contract_types/

## Tach

- https://docs.gauge.sh/usage/configuration/
- https://docs.gauge.sh/usage/interfaces/
- https://docs.gauge.sh/usage/layers/
- https://docs.gauge.sh/usage/deprecate/
- https://docs.gauge.sh/usage/unchecked-modules/