# Buttress — Custom Contract Types & Plugin Architecture Developer Guide

## 1. Overview & Architecture

Buttress provides a production-grade, extensible plugin architecture that empowers engineering organizations to author, discover, configure, validate, and execute custom Python architecture contracts without modifying Buttress's core codebase.

Custom contracts operate on the identical underlying domain entities as Buttress's built-in contracts:
- `DependencyGraph`: The directed graph containing all source modules, packages, and resolved import sites.
- `Finding`: Normalized architectural violation with a deterministic SHA-256 fingerprint, source location, and remediation guidance.
- `ContractResult`: Result object reporting pass/fail state, findings, execution duration, and metadata.

### Architectural Invariants

1. **First-Class Execution**: Custom contracts execute alongside built-in contracts inside `ContractService.evaluate_all()` and `Project.check()`.
2. **Resilient Failure Isolation**: Any unexpected runtime exception or crash within a custom contract is converted into an `ERROR` finding with full diagnostic traceback without terminating the evaluation of remaining contracts.
3. **Strict Path Traversal Protection**: Local plugin files must reside within the project root boundary. Traversal attempts (e.g. `../../etc/rules.py`) are rejected with `SecurityTraversalError`.
4. **Metadata & Introspection**: Every contract class declares introspectable metadata (`contract_type`, `description`, `required_fields`, `optional_fields`) consumed by the CLI (`buttress contracts list`), REST API (`GET /api/v1/contracts/types`), and UI.
5. **Multi-Format Discovery**: Custom contracts can be loaded from local Python source files (`.py`), installed Python packages via module notation, or Python entry points (`buttress.contracts`).

---

## 2. Contract Interface Reference

All custom contracts must inherit from `buttress.contracts.base.ContractBase` (or `BaseContract`).

### Public Base Class: `ContractBase`

```python
from buttress.contracts.base import ContractBase, ContractResult
from buttress.domain.finding import Finding, Severity, SourceLocation
from buttress.domain.graph import DependencyGraph

class MyCustomContract(ContractBase):
    # Required: Unique contract identifier in lower_snake_case
    contract_type = "my_custom_type"
    
    # Optional: Human-readable documentation and field schemas
    description = "Enforces my custom architecture rule."
    required_fields = ("my_param",)
    optional_fields = ("allow_submodules", "severity", "guidance")

    def __init__(
        self,
        name: str,
        my_param: str,
        allow_submodules: bool = False,
        severity: Severity = Severity.ERROR,
        guidance: str = "Correct the import relationship according to architecture guidelines.",
        **kwargs,
    ) -> None:
        super().__init__(name=name, severity=severity, guidance=guidance, **kwargs)
        self.my_param = my_param
        self.allow_submodules = allow_submodules

    def evaluate(self, graph: DependencyGraph, context: object = None) -> ContractResult:
        findings = []
        # Query the dependency graph:
        # graph.nodes -> set of all modules
        # graph.direct_dependencies(node) -> set of directly imported modules
        # graph.direct_dependents(node) -> set of modules that import this node
        
        # Helper to construct normalized findings:
        finding = self.create_finding(
            message=f"Violation message in {self.name}",
            source_module="app.services",
            target_module="app.data",
            severity=self.severity,
            guidance=self.guidance,
        )
        findings.append(finding)

        return self.create_result(passed=len(findings) == 0, findings=findings)
```

### Factory & Helper Methods on `ContractBase`

- `self.create_finding(message, source_module, target_module=None, severity=None, location=None, guidance=None, dependency_chain=()) -> Finding`:
  Constructs a standard, immutable `Finding` entity with an automatically computed 64-character SHA-256 fingerprint for baseline tracking.
- `self.create_result(passed, findings=(), warnings=(), execution_time_seconds=0.0) -> ContractResult`:
  Constructs the evaluation result with execution timing and findings.

---

## 3. Configuration Reference (`buttress.toml`)

Custom contracts are declared in `buttress.toml` or `pyproject.toml` under `[tool.buttress]`.

### Declaring Plugins

Declare the list of plugin files or module paths in the `plugins` array:

```toml
# Load from local project file paths relative to project root:
plugins = [
    "rules/naming_convention.py",
    "rules/max_dependencies.py",
    "my_enterprise_package.contracts",
]

[[contracts]]
name = "Service Naming Governance"
type = "naming_convention"
package_pattern = "app.services.*"
allowed_suffixes = ["_service", "_svc"]
severity = "error"

[[contracts]]
name = "Coupling Hotspot Limit"
type = "max_dependencies"
max_imports = 10
exempt_modules = ["app.facade", "app.container"]
severity = "warning"
```

---

## 4. Plugin Discovery & Loading Mechanisms

### Method 1: Local File Path
Specify a relative or absolute `.py` file path:
```toml
plugins = ["contracts/team_boundaries.py"]
```
You can also specify a specific class name using the `:` delimiter:
```toml
plugins = ["contracts/multi_rules.py:SecurityRuleContract"]
```

### Method 2: Installed Python Package / Module
Specify an installed Python module available on `sys.path`:
```toml
plugins = ["acme_corp_architecture.contracts"]
```

### Method 3: Python Packaging Entry Points
If you are distributing your custom contracts as a reusable PyPI package, declare entry points in your `pyproject.toml`:
```toml
[project.entry-points."buttress.contracts"]
custom_naming = "acme_corp_architecture.naming:NamingConventionContract"
max_coupling = "acme_corp_architecture.coupling:MaxDependenciesContract"
```
Buttress automatically discovers and registers all packages advertising the `buttress.contracts` group.

---

## 5. Walkthrough: Three Working Example Plugins

Three reference plugins are included in `examples/plugins/`:

### Example 1: `NamingConventionContract`
- **File**: `examples/plugins/naming_convention.py`
- **Purpose**: Enforces that all modules in a designated package namespace end with approved suffixes and do not use prohibited prefixes.
- **Configuration**:
  ```toml
  [[contracts]]
  name = "Service Naming"
  type = "naming_convention"
  package_pattern = "app.services.*"
  allowed_suffixes = ["_service"]
  disallowed_prefixes = ["_internal"]
  ```

### Example 2: `MaxDependenciesContract`
- **File**: `examples/plugins/max_dependencies.py`
- **Purpose**: Restricts the maximum number of direct imports (efferent coupling $C_e$) allowed in any single module, curbing monolithic components.
- **Configuration**:
  ```toml
  [[contracts]]
  name = "Max Direct Imports"
  type = "max_dependencies"
  max_imports = 8
  monitored_packages = ["app.domain.*"]
  ```

### Example 3: `ModuleOwnershipContract`
- **File**: `examples/plugins/module_ownership.py`
- **Purpose**: Enforces domain boundaries across engineering teams. Verifies that modules owned by one team cannot import another team's private modules without explicit exceptions.
- **Configuration**:
  ```toml
  [[contracts]]
  name = "Team Boundaries"
  type = "module_ownership"
  ownership_map = { "app.billing.*" = "BillingTeam", "app.auth.*" = "AuthTeam" }
  shared_packages = ["app.shared.*"]
  cross_team_exceptions = ["app.billing.invoice -> app.auth.client"]
  ```

---

## 6. CLI, REST API & Visual Platform Inspection

### CLI Inspection
List all registered contract types (built-in and custom):
```bash
buttress contracts list
```
Filter for custom plugins only:
```bash
buttress contracts list --plugins-only
```
Export structured JSON metadata:
```bash
buttress contracts list --json
```

### REST API
Discover all available contract types and required fields:
```http
GET /api/v1/contracts/types
```
Response:
```json
{
  "types": [
    {
      "contract_type": "naming_convention",
      "class_name": "NamingConventionContract",
      "is_builtin": false,
      "description": "Enforces naming convention suffixes and prohibited prefixes on modules.",
      "required_fields": ["package_pattern", "allowed_suffixes"],
      "optional_fields": ["disallowed_prefixes", "severity", "guidance"],
      "source": "examples/plugins/naming_convention.py"
    }
  ],
  "count": 8
}
```

### Visual Web Platform
In the web interface (`buttress show` / `http://127.0.0.1:8765`), open the **Contracts & Policies** view:
1. Custom contracts are clearly marked with a `PLUGIN: <type>` badge.
2. The **New Contract** modal dynamically populates the contract type dropdown with registered custom types and renders input fields for all declared `required_fields`.

---

## 7. Security Considerations

1. **Trusted Execution Boundary**: Custom plugins execute Python code within the host Python runtime. Plugins are intended to be authored and reviewed by trusted organization developers.
2. **Path Traversal Protection**: Buttress validates all file paths against the project root boundary using `Path.resolve()`. Any path attempting directory traversal outside the project directory raises `SecurityTraversalError` (`[INF_SECURITY_TRAVERSAL]`).
3. **Resilient Sandboxing**: Plugin evaluation crashes are caught and quarantined as structured findings with error code `PLG_LOAD_FAILED` or runtime crash tracebacks, ensuring that CI/CD runs never exit with untracked Python exceptions.

---

## 8. Troubleshooting Guide

| Issue | Cause | Remediation |
| :--- | :--- | :--- |
| `[PLG_LOAD_FAILED] File not found` | The plugin file path declared in `plugins = [...]` does not exist. | Verify the relative path from your project root. |
| `[INF_SECURITY_TRAVERSAL]` | Plugin path resolves outside project root boundary. | Place plugin files inside the repository directory tree or install as an importable module. |
| `[CFG_UNKNOWN_CONTRACT_TYPE]` | Contract type in `[[contracts]]` does not match any registered built-in or plugin type. | Verify plugin file is declared in `plugins = [...]` in `buttress.toml` and that `contract_type` on the class matches. |
| `[CFG_CONFLICTING_CONFIGURATION] requires field '...'` | Contract configuration in `buttress.toml` is missing a mandatory parameter. | Check the plugin class's `required_fields` declaration and provide the missing keys in TOML. |
| Class must inherit from `BaseContract` | Plugin class does not inherit from `buttress.contracts.base.ContractBase`. | Inherit from `ContractBase` and implement `evaluate(self, graph)`. |
