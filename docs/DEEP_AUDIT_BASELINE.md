# Buttress — Four-Pillar Deep Technical Audit: Baseline Inspection

**Document:** `docs/DEEP_AUDIT_BASELINE.md`  
**Date:** 2026-11-16  
**Auditor:** Principal Software Architect, Static Analysis Specialist, Security Engineer, QA Architect  
**Repository:** `https://github.com/v3ravani/buttress`  
**Audit Branch:** `main`  
**HEAD Commit:** `bb39a45` (`chore(release): merge Stage 2 desktop visual architecture platform into main`)  
**Parent Commits:** `6c7c0c3` (Stage 1 release/audit) & `9ebb703` (Stage 2 verified branch)  
**Remote Sync:** Synchronized with `origin/main` (clean working tree, zero uncommitted changes)  

---

## 1. Audit Environment & Platform Specifications

| Environment Attribute | Specification / Value |
|---|---|
| **Operating System** | Windows 11 Pro 64-bit (`win32`, AMD64) |
| **Python Runtime** | Python 3.14.6 (tags/v3.14.6:2cf9330, Feb 3 2026) |
| **Node.js Runtime** | Node.js v24.18.0 |
| **Package Manager** | npm 11.16.0 / pip 26.1.2 |
| **Core Analysis Tooling** | LibCST 1.9.0, Grimp 3.20, Click 8.4.2, Rich 15.0.0 |
| **Test Framework** | pytest 9.1.1, pytest-cov 7.1.0, pytest-asyncio 1.4.0, coverage 7.17.3 |
| **CI / CD Environment** | GitHub Actions (`ubuntu-latest`, `windows-latest` on Python 3.10, 3.11, 3.12, 3.13) |
| **Package Installation** | Editable local installation (`buttress 0.1.0a1` from `c:\Users\ravan\buttress`) |

---

## 2. Project Architecture & Subsystem Layout

```
buttress/
├── .github/workflows/ci.yml       # 8-matrix CI workflow (Py 3.10-3.13 on Ubuntu/Windows)
├── docs/                          # Comprehensive specifications, manuals, and audit records
├── pyproject.toml                 # Build config, setuptools package data, dependencies, pytest
├── src/buttress/
│   ├── analysis/                  # AST, LibCST, external package classification, symbol extraction
│   ├── api/                       # Public programmatic API (buttress.api.project.Project)
│   ├── application/               # Hexagonal Application Services:
│   │   ├── analysis_service.py    # Project discovery, file parsing, graph assembly
│   │   ├── baseline_service.py    # Baseline creation, serialization, drift comparison
│   │   ├── contract_service.py    # Contract evaluation, finding generation, suppression
│   │   ├── report_service.py      # Terminal, JSON, SARIF 2.1.0, DOT, Mermaid formatting
│   │   ├── sync_service.py        # Config synchronization and boundary proposal generation
│   │   └── test_impact_service.py # Git diff reachability and affected test selection
│   ├── cli/                       # Click CLI commands and Rich terminal formatters:
│   │   ├── entrypoint.py          # Central CLI entrypoint (buttress)
│   │   └── commands/              # 18 subcommands (scan, check, show, sync, report, etc.)
│   ├── configuration/             # Hierarchical config loader, domain models, schema validation
│   ├── contracts/                 # Contract implementations (forbidden, layers, acyclic, etc.)
│   ├── domain/                    # Core business models (DependencyGraph, Finding, Module, etc.)
│   ├── infrastructure/            # SQLite cache, VCS Git adapter, Exporters, Grimp adapter
│   ├── integrations/              # Pytest plugin, Pre-commit hook generator, GitHub Actions
│   ├── plugins/                   # Dynamic contract plugin manager
│   ├── server/                    # Local HTTP server, security sandbox, and REST API:
│   │   ├── server.py              # ThreadingHTTPServer with port probing and graceful shutdown
│   │   ├── router.py              # Regex route dispatcher with 405 rejection and trailing slash
│   │   ├── security.py            # Loopback binding, origin verification, path traversal checks
│   │   ├── api/handlers.py        # REST endpoints (/api/v1/*)
│   │   └── static/                # Single-page application (HTML, strict light theme CSS, vanilla JS)
│   └── utils/                     # Path normalization and coordinate helpers
└── tests/unit/                    # 21 test modules (211 unit, integration, and E2E scenario tests)
```

---

## 3. Implemented Subsystems & Interface Matrix

| Subsystem | Primary Implementation | Exposed Interfaces | Status |
|---|---|---|:---:|
| **Source Import Parser** | `analysis.engine`, `analysis.parser` | `SourceImportExtractor`, `LibCST` | Active |
| **Dependency Graph Engine** | `domain.graph` | `DependencyGraph`, iterative Tarjan SCC | Active |
| **Contracts & Policies** | `contracts.*`, `domain.policy` | `Forbidden`, `Layers`, `Independence`, `ModulePolicy` | Active |
| **Application Services** | `application.*` | `AnalysisService`, `ContractService`, `ReportService` | Active |
| **CLI & Commands** | `cli.entrypoint`, `cli.commands.*` | 18 CLI commands including `show`, `scan`, `check` | Active |
| **Public Python API** | `api.project` | `Project.open()`, `Project.scan()`, `Project.check()` | Active |
| **Metadata Caching** | `infrastructure.cache` | `SqliteCacheStore`, `CacheManager` | Active |
| **Baselines & Drift** | `application.baseline_service` | `buttress.baseline.json` grandfathering | Active |
| **Test Impact Analysis** | `application.test_impact_service` | Pytest `--buttress-impacted-only` plugin | Active |
| **Local HTTP Server** | `server.server`, `server.router` | REST API (`/api/v1/*`), static file sandbox | Active |
| **Frontend Visual SPA** | `server.static/*` | 11 browser views, interactive SVG graph, zero badges | Active |

---

## 4. Initial Baseline Test Verification

Prior to this deep audit, the test suite was executed against commit `bb39a45`:
- **Total Tests Collected:** 211 items across 21 test modules.
- **Total Tests Passing:** 211 passed in 1111.21s (local Windows 3.14.6 environment).
- **Failures / Errors:** 0.
- **Skipped / Xfailed:** 0.
- **GitHub Actions CI:** Workflow run `43855546162` 100% GREEN across all 8 matrix jobs (Python 3.10–3.13 on Ubuntu 24.04 and Windows Server 2022).

---

## 5. Identified Discrepancies & Audit Scope Targets

1. **Version Reconciliation (`pyproject.toml` vs Target Release):**
   - `pyproject.toml` currently declares `version = "0.1.0a1"`.
   - Stage 2 product specifications target release `v0.2.0`.
   - The versioning strategy across package metadata, CLI version command (`buttress --version`), documentation, and release readiness must be audited and aligned.
2. **README Documentation Drift:**
   - `README.md` lines 100–105 state Stage 1 is "Current" and Stage 2 is "Future work", despite Stage 2 having been merged into `main`.
   - `buttress show` is not mentioned in README quickstart or CLI reference tables.
3. **Packaging Deprecation Warnings:**
   - Setuptools 84 emits deprecation warnings regarding `project.license` as a TOML table (recommending SPDX string or `project.license-files`) and deprecated license classifiers.
4. **Tarjan SCC Scalability Verification:**
   - Confirm iterative implementation on arbitrary monorepo graphs (up to 5,000 synthetic modules).
5. **Real Browser Automation & Zero-Badge Verification:**
   - Execute live browser testing with Playwright to verify all 11 pages, modal focus traps, mobile drawers, and zero-badge styling.

