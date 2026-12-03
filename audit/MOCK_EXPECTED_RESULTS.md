# Mock Codebase Expected Results

| Check / Capability | Expected Behavior |
| --- | --- |
| `buttress scan` | Discovers `shop` modules under `src/`, detects cycle `shop.services.billing_a` <-> `shop.services.billing_b`, detects external imports `pydantic` and `tomli`, records `from . import internal_pool` as `shop.infra.internal_pool`. |
| `buttress check` | Exit code `1` (violations found); detects `NoLegacyCrypto`, `AppLayers` (2 violations: `pricing -> db`, `order_service -> schemas`), `InfraPublicInterface` (`report_svc -> internal_pool`), `ServicesAcyclicSiblings` (`billing_a <-> billing_b`), `DomainProtected` (`routes -> exceptions`), and `DeprecatedDependency` (`order_service -> legacy_crypto`). |
| `buttress check --profile ci` | `treat_warnings_as_errors = true` promotes warnings to errors. |
| `buttress check-external` | Flags `tomli` as undeclared in `pyproject.toml`; `pydantic` is declared. |
| `buttress contracts audit` | Reports stale inline suppression `# buttress: ignore[NonExistentRule]` in `order_service.py` (or unmatched rule). |
| `buttress fix --dry-run` | Proposes remediations for `order_service.py` (unused forbidden import, `TYPE_CHECKING` guard, stale ignore) and `report_svc.py` (public facade). |
| `buttress report --format json/sarif/dot/mermaid` | Produces valid JSON, SARIF 2.1.0 (1-based columns), DOT, and Mermaid output. |
