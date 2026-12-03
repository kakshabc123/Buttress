# Mock Codebase Test Results (`audit/mock_codebase/`)

All CLI, Python SDK, REST API, and disposable-copy remediation checks were executed against `audit/mock_codebase/` at commit `249bd4538b0467257289509573c1d55e943cdfbb`.

## 1. CLI Results
- `buttress --root audit/mock_codebase config validate` -> Exit `0` (`buttress.toml` valid).
- `buttress --root audit/mock_codebase scan --format json` -> Exit `0` (`18` nodes, `21` edges, `1` cycle `billing_a <-> billing_b`, `1` unresolved import `tomli` in `src/shop/infra/db.py:2`).
- `buttress --root audit/mock_codebase check --format json` -> Exit `1` (`6` contracts, `2` passed, `4` failed, `30` findings: `5` error, `25` warning).
- `buttress --root audit/mock_codebase --profile ci check --format json` -> Exit `4` (`Analysis Incomplete: Found 1 unresolved import(s) with strict analysis enabled.` because `profiles.ci.strict = true`).
- `buttress --root audit/mock_codebase check-external --format json` -> Exit `0` (JSON `"status": "fail"`, `"passed": false`, `"uninstalled_modules": ["tomli"]` — non-strict mode exits 0 by design per #49).
- `buttress --root audit/mock_codebase check-external --strict --format json` -> Exit `1`.
- `buttress --root audit/mock_codebase contracts audit` -> Exit `0`, reported `Stale Inline Suppressions (1): NonExistentRule at src/shop/services/order_service.py:15`.
- `buttress --root audit/mock_codebase fix --preview --include-stale` -> Exit `0`, proposed 4 eligible fixes (`type_checking_guard` on `order_service.py`, `lazy_import_wrapper` on `billing_a.py`, `remove_unused_forbidden_import` on `routes.py`, `remove_stale_ignore_comment` on `order_service.py`) and reported 1 conflict in `order_service.py`.
- `buttress --root audit/mock_codebase cache status` -> Exit `0`.
- `buttress --root audit/mock_codebase check --format sarif` -> Exit `1` (valid SARIF 2.1.0 output).
- `buttress --root audit/mock_codebase report shop.services.order_service --format json` -> Exit `0`.

## 2. Python SDK, REST API & Disposable Remediation (`audit/evidence/run_mock_audit.py`)
- `Project.open()` / `scan(force=True)` / `check()` / `audit_contracts()` / `check_external_dependencies()` / `evaluate_remediations()` / `export_report("dot"|"mermaid"|"sarif"|"plain")` all executed cleanly.
- All 18 REST API probes (`/api/v1/project`, `/graph`, `/modules/{id}`, `/modules/nonexistent.mod` [404], `/cycles`, `/health`, `/contracts`, `/contracts/types`, `/contracts/audit`, `/dependencies/external`, `/dependencies/path`, `/remediations/rules`, `/remediations/plan`, `/settings`, `/help/cli`, `/about`, `/docs/setup`, `/docs/nonexistent_doc` [404]) returned expected status codes and schema keys.
- Disposable remediation (`apply_remediations` + `rollback_remediation`): modified `order_service.py`, `billing_a.py`, `routes.py` (`verification_status: "partial"`), and rolled back cleanly (`rolled_back: true`, `rollback_verification: "success"`).
