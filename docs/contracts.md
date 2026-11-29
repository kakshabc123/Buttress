# Architectural Contracts Specification

Buttress supports 7 built-in structural contract types, explicit module policies (`[[modules]]`), declarative custom rules (`type = "custom"` or `"declarative"`), and extensible Python entry-point plugins (`buttress.contracts`).

## 1. Configuration Formats in `buttress.toml`

Contracts may be declared either as array-of-tables (`[[contracts]]` with a `type` field) or grouped under `[contracts.<type>]` sections. Inline suppressions in Python files use `# buttress: ignore[RuleName]` or `# buttress: ignore` above or on the offending import statement.

## 2. Built-in Contract Types

### 2.1 `forbidden` (`ForbiddenContract`)

Prohibits direct or transitive imports from source modules to forbidden target modules or packages.

- **Required fields:** `source_modules`, `forbidden_modules`
- **Optional fields:** `allow_indirect` (bool), `as_packages` (bool), `ignore_imports` (list), `severity`

```toml
[[contracts]]
name = "No Domain to Web Imports"
type = "forbidden"
source_modules = ["app.domain"]
forbidden_modules = ["app.web", "fastapi"]
allow_indirect = false
as_packages = true
severity = "error"
```

### 2.2 `protected` (`ProtectedContract`)

Restricts internal modules or packages so that only explicitly authorized caller modules may import them.

- **Required fields:** `packages`, `allowed_importers`
- **Optional fields:** `ignore_imports`, `severity`

```toml
[[contracts]]
name = "Protect Internal Vault"
type = "protected"
packages = ["app.internal.vault"]
allowed_importers = ["app.auth.service"]
```

### 2.3 `layers` (`LayersContract`)

Enforces unidirectional downward dependency flow across ordered architectural tiers (highest tier first, lowest tier last).

- **Required fields:** `layers` (ordered list of layer names, tier strings, or layer dictionaries; `dimensions` may be used for multi-dimensional layering)
- **Optional fields:** `containers`, `optional_layers`, `exhaustive`, `closed`, `ignore_imports`, `severity`

```toml
[[contracts]]
name = "Clean Architecture Layers"
type = "layers"
containers = ["app"]
layers = ["api", "application", "domain", "infrastructure"]
closed = false
exhaustive = false
```

### 2.4 `independence` (`IndependenceContract`)

Enforces strict mutual isolation among a set of sibling feature modules or bounded contexts so none imports another.

- **Required fields:** `modules`
- **Optional fields:** `ignore_imports`, `severity`

```toml
[[contracts]]
name = "Isolated Vertical Slices"
type = "independence"
modules = ["app.billing", "app.inventory", "app.shipping"]
```

### 2.5 `acyclic_siblings` (`AcyclicSiblingsContract`)

Prohibits circular dependency chains among peer subpackages under a declared parent package root.

- **Required fields:** `parent_package`
- **Optional fields:** `recursive` (bool), `max_depth` (int), `ignore_imports`, `severity`

```toml
[[contracts]]
name = "Acyclic Services"
type = "acyclic_siblings"
parent_package = "app.services"
recursive = true
```

### 2.6 `module_policy` (`ModulePolicyContract`) and `[[modules]]`

Enforces explicit dependency allowlists (`depends_on`), denylists (`cannot_depend_on`), visibility scopes, domain tags, and deprecated dependency warnings per module. Declared primarily via top-level `[[modules]]` entries or explicit `module_policy` contracts.

- **Fields (`[[modules]]`):** `path`, `depends_on`, `cannot_depend_on`, `visibility`, `interface`, `strict`, `domain`, `deprecated_dependencies`

```toml
[[modules]]
path = "app.domain"
depends_on = ["app.shared"]
cannot_depend_on = ["app.web", "app.infrastructure"]
visibility = ["app.application", "app.web"]
strict = true
```

### 2.7 `public_interface` (`PublicInterfaceContract`)

Restricts external importers of a package to symbols exposed via `__all__` or an explicit `public_interface` list.

- **Required fields:** `module_path`, `public_interface`
- **Optional fields:** `exclusive` (bool), `ignore_imports`, `severity`

```toml
[[contracts]]
name = "Public Auth Facade"
type = "public_interface"
module_path = "app.auth"
public_interface = ["authenticate", "AuthToken"]
exclusive = true
```

## 3. Declarative Custom Contracts (`custom` / `declarative`)

`DeclarativeContract` supports custom governance rules defined cleanly in TOML or through the Web UI Contract Builder without writing custom Python classes.

Supported `capability` values (`DeclarativeCapability`):

| Capability | Purpose | Key Configuration Fields |
| --- | --- | --- |
| `forbidden_dependencies` | Block imports matching source and target patterns | `source_pattern`, `forbidden_pattern`, `allow_indirect`, `as_packages` |
| `allowed_dependencies` | Allow imports only toward explicitly listed target prefixes | `module_pattern`, `allowed_targets`, `as_packages` |
| `max_dependency_limit` | Cap efferent or total dependencies per matched module | `module_pattern`, `metric`, `max_count` |
| `naming_convention` | Validate module names against prefix, suffix, or regex rules | `module_pattern`, `required_prefix`, `required_suffix`, `regex_pattern` |
| `module_ownership` | Prevent unapproved cross-boundary calls between ownership zones | `ownership_map`, `disallow_cross_boundary`, `allowed_cross_boundary` |
| `restricted_imports` | Restrict who may import sensitive modules | `restricted_targets`, `allowed_importers` |

## 4. Contract Consistency Auditing

Run `buttress contracts audit` (or click **Audit Rules** in the Contracts view) to inspect your rule set via `ContractAnalyzer`:
- Contradictory rules (overlapping allow and forbid targets).
- Ineffective contracts (patterns matching zero scanned modules).
- Unmatched `ignore_imports` exemptions or stale `# buttress: ignore` inline comments.
