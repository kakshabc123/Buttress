# Mock Codebase Test Results (`audit/mock_codebase/`)

Executed against local-only `audit/mock_codebase/` at commit `249bd4538b0467257289509573c1d55e943cdfbb`.

## 1. CLI Results
- `buttress --root audit/mock_codebase config validate` -> Exit `0` (`buttress.toml` valid).
- `buttress --root audit/mock_codebase scan --format json` -> Exit `0` (`audit/evidence/cli/scan.json`: `18` nodes, `21` edges, `1` cycle `billing_a <-> billing_b`, `1` unresolved import `tomli` in `src/shop/infra/db.py:2`).
- `buttress --root audit/mock_codebase check --format json` -> Exit `1` (`audit/evidence/cli/check.json`: `6` contracts, `2` passed, `4` failed, `30` findings: `5` error, `25` warning).
- `buttress --root audit/mock_codebase --profile ci check --format json` -> Exit `4` (`Analysis Incomplete: Found 1 unresolved import(s) with strict analysis enabled.` because `profiles.ci.strict = true`).
- `buttress --root audit/mock_codebase check-external --format json` -> Exit `0` (`audit/evidence/cli/check_external.json`: `"status": "fail"`, `"uninstalled_modules": ["tomli"]`).
- `buttress --root audit/mock_codebase check-external --strict --format json` -> Exit `1` (`audit/evidence/cli/check_external_strict.json`).
- `buttress --root audit/mock_codebase contracts audit` -> Exit `0` (`audit/evidence/cli/contracts_audit.txt`: `Stale Inline Suppressions (1): NonExistentRule at src/shop/services/order_service.py:15`).
- `buttress --root audit/mock_codebase fix --preview --include-stale` -> Exit `0` (`audit/evidence/cli/fix_preview.txt`):
  - Proposed 4 non-conflicting eligible fixes: `Wrap Import in TYPE_CHECKING Guard` (`order_service.py`), `Convert to Lazy Function Import` (`billing_a.py`), `Remove Unused Prohibited Import` (`routes.py`, removing unused `from shop.domain import *`), and `Remove Obsolete Ignore Directive` (`order_service.py`).
  - Reported 1 conflict in `order_service.py`: `Remove Unused Prohibited Import` (lines 4–5, targeting unused `import shop.infra.legacy_crypto`) overlapped with `Replace with Public Facade` (lines 4–4, from `[[deprecated_dependencies]]`), excluding both from automatic application.
- `buttress --root audit/mock_codebase cache status` -> Exit `0` (`audit/evidence/cli/cache_status.txt`).
- `buttress --root audit/mock_codebase check --format sarif` -> Exit `1` (`audit/evidence/cli/check.sarif.json`, 140 KB SARIF 2.1.0).
- `buttress --root audit/mock_codebase report shop.services.order_service --format json` -> Exit `0` (`audit/evidence/cli/module_report.json`).

## 2. Python SDK, REST `GET` Smoke Probes & Disposable Remediation (`audit/evidence/run_mock_audit.py`)
- Python SDK (`audit/evidence/api/sdk_summary.json`): `Project.open()`, `scan(force=True)`, `check()`, `audit_contracts()`, `check_external_dependencies()`, `evaluate_remediations()`, and `export_report("dot"|"mermaid"|"sarif"|"plain")` succeeded.
- REST `GET` smoke probes (`audit/evidence/api/rest_endpoints.json`): 18 `GET` endpoints probed (`16` returned `200`, `2` invalid lookups returned `404`). Mutating `POST`/`PUT`/`DELETE` endpoints were not exercised on `mock_codebase/`.
- Disposable remediation (`audit/evidence/api/remediation_disposable.json`): `apply_remediations(include_stale_suppressions=True)` modified `order_service.py`, `billing_a.py`, and `routes.py` with `verification_status: "partial"` (intentional remaining violations in `pricing.py` and `report_svc.py`); `rollback_remediation()` restored files with `rolled_back: true` and `rollback_verification: "success"`.
