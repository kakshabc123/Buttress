# Production Codebase Inventory (`src/buttress/`)

Reviewed **136 Python modules** across `src/buttress/` plus **22 Web UI JS modules** under `src/buttress/server/static/js/`:

| Package | Python Files | JS Files | Review Status |
| --- | --- | --- | --- |
| `src/buttress/` (root) | 3 | 0 | Reviewed (`__init__.py`, `__main__.py`, `version.py`) |
| `src/buttress/analysis/` | 9 | 0 | Reviewed (`discovery`, `external`, `extractor`, `interfaces`, `manifest_parser`, `resolver`, `scanner`, `stdlib`, `__init__`) |
| `src/buttress/api/` | 6 | 0 | Reviewed (`analysis`, `baselines`, `contracts`, `project`, `synchronization`, `__init__`) |
| `src/buttress/application/` | 9 | 0 | Reviewed (`analysis_service`, `baseline_service`, `context`, `contract_service`, `git_revision`, `report_service`, `sync_service`, `test_impact_service`, `__init__`) |
| `src/buttress/cli/` | 27 | 0 | Reviewed (`entrypoint`, `errors`, `formatters/console`, all 22 command modules) |
| `src/buttress/configuration/` | 10 | 0 | Reviewed (`discovery`, `domain`, `loader`, `migration`, `models`, `precedence`, `schema`, `validator`, `writer`, `__init__`) |
| `src/buttress/contracts/` | 12 | 0 | Reviewed (all 9 contract evaluators + `analyzer`, `base`, `registry`) |
| `src/buttress/domain/` | 10 | 0 | Reviewed (`baseline`, `contract`, `exceptions`, `finding`, `graph`, `import_statement`, `module`, `policy`, `suppression`, `__init__`) |
| `src/buttress/infrastructure/` | 11 | 0 | Reviewed (`cache/`, `exporters/`, `vcs/git_adapter`, `grimp_adapter`) |
| `src/buttress/integrations/` | 4 | 0 | Reviewed (`github_actions`, `pre_commit`, `pytest_plugin`, `__init__`) |
| `src/buttress/plugins/` | 3 | 0 | Reviewed (`loader`, `manager`, `__init__`) |
| `src/buttress/remediation/` | 18 | 0 | Reviewed (`service`, `conflicts`, `diff`, `models`, `transaction`, `transformer`, `verifier`, `rules/`, `rules/builtin/`) |
| `src/buttress/server/` | 7 | 22 | Reviewed (`server`, `router`, `security`, `api/handlers`, `api/metadata`, all JS views/core/graph/components) |
| `src/buttress/utils/` | 3 | 0 | Reviewed (`atomic_write`, `path_utils`, `__init__`) |
| **Total** | **136** | **22** | **100% of `src/buttress/` modules reviewed** |
