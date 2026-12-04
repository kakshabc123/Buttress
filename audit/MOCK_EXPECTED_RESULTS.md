# Mock Codebase Expected Results

| Check / Capability | Expected Behavior |
| --- | --- |
| `buttress scan` | Discovers `shop` modules under `src/`, detects cycle `shop.services.billing_a` <-> `shop.services.billing_b`, detects external imports `pydantic` and `tomli`, records `from . import internal_pool` as `shop.infra.internal_pool`. |
| `buttress check` | Exit code `1` (violations found); detects `NoLegacyCrypto`, `AppLayers` (2 violations: `pricing -> db`, `order_service -> schemas`), `InfraPublicInterface` (`report_svc -> internal_pool`), `ServicesAcyclicSiblings` (`billing_a <-> billing_b`), `DomainProtected` (`routes -> exceptions`), and `DeprecatedDependency` (`order_service -> legacy_crypto`). |
| `buttress check --profile ci` | `profiles.ci.strict = true` triggers exit code `4` (`Analysis Incomplete`) if any unresolved import (`tomli` when uninstalled) is present. |
| `buttress check-external` | Flags `tomli` as uninstalled/undeclared relative to `pyproject.toml`; `pydantic` is declared. Exits `0` in non-strict mode, `1` with `--strict`. |
| `buttress contracts audit` | Reports stale inline suppression `# buttress: ignore[NonExistentRule]` in `order_service.py`. |
| `buttress fix --preview --include-stale` | Proposes non-conflicting fixes for `order_service.py` (`TYPE_CHECKING` guard, stale ignore), `billing_a.py` (lazy import), and `routes.py` (unused wildcard `from shop.domain import *`), and flags a conflict on `order_service.py` line 4 between `Remove Unused Prohibited Import` and `Replace with Public Facade` (from `[[deprecated_dependencies]]`). |
| `buttress check --format sarif` / `Project.export_report()` | Produces valid SARIF 2.1.0 (1-based columns), JSON, DOT, and Mermaid output. |
