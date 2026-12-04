# Buttress Pre-Feature Audit Plan

1. **Baseline Verification:** Run `ruff check src tests`, `mypy src/buttress`, `pytest tests/unit --cov=buttress`, `pytest tests/e2e/test_browser_audit.py`, and `pytest tests/parity`.
2. **Mock Codebase (`audit/mock_codebase/`):** Build a multi-package Python project (`core`, `infra`, `services`, `web`, `plugins_demo`, `tests`) exercising:
   - `layers` (with `dimensions`, `optional_layers`, `exhaustive_ignores`, `ignore_imports`)
   - `forbidden`, `protected`, `independence`, `acyclic_siblings`, `public_interface`, `module_policy` (`[[modules]]`), and `custom` (`DeclarativeContract`)
   - `includes` + `[profiles.<name>]` inheritance and overrides
   - Relative/absolute imports, `TYPE_CHECKING`, dynamic/conditional imports, re-exports, aliases, wildcard imports, and unresolved imports
   - External manifest checking (`pyproject.toml` / `requirements.txt`)
   - LibCST auto-remediation targets (unused forbidden import, `TYPE_CHECKING` guard, public facade, lazy import, deprecation, stale inline ignore) on disposable copies
   - Baselines and `test-impact`
3. **End-to-End Behavioral Testing:** Exercise CLI commands/exit codes, Python SDK (`Project`, `scan_project`, `check_project`), REST API (`/api/v1/*`), Web UI (Playwright), cache persistence/recovery, and remediation/rollback.
4. **Systematic Source Code Audit:** Review `src/buttress/` across `analysis/`, `api/`, `application/`, `cli/`, `configuration/`, `contracts/`, `domain/`, `infrastructure/`, `integrations/`, `plugins/`, `remediation/`, `server/`, and `utils/`.
5. **Issue Triage & Reporting:** Reproduce every suspected bug, cross-check against open/closed GitHub issues, and file clean, evidence-backed GitHub issues for confirmed defects.
