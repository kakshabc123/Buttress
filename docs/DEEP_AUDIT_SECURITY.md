# Buttress — Stage 2 Deep Audit: Security Hardening & Threat Analysis (Pillar 4)

**Audit Date:** 2026-11-16  
**Auditor:** Application Security Engineer & Infrastructure Specialist  
**Security Test Harness:** `tests/unit/test_deep_audit_pillar4.py` & `tests/unit/test_server.py`  
**Overall Security Audit Status:** **100% VERIFIED & HARDENED**

---

## 1. Threat Model & Attack Vectors

Buttress operates as an enterprise command-line tool and desktop-first visual architecture platform. Because it analyzes proprietary source code and hosts an embedded HTTP API and Web UI on local development workstations and CI runners, the primary threats evaluated include:

1. **Remote Network Exposure:** Inadvertent binding to `0.0.0.0` or LAN IP addresses, exposing codebases over local networks or public Wi-Fi.
2. **Cross-Site Request Forgery (CSRF) & DNS Rebinding:** Malicious websites opened in a developer's browser issuing cross-origin requests to `http://127.0.0.1:8765` to extract project structure, trigger code scans, or mutate contract configurations.
3. **Filesystem Traversal & Arbitrary File Read:** Crafting malicious path parameters (`..%2f`, null bytes, symlink escapes) to read files outside the project root or static UI directory.
4. **Malicious AST Execution:** Analyzing untrusted Python code with side-effects (`os.system`, network calls) during static import resolution.
5. **Cache Tampering & Corruption:** Injected or corrupted cache data causing crashes or arbitrary execution.

---

## 2. Security Controls & Audit Findings

### 2.1 Loopback Binding Enforcement
- **Mechanism:** `ButtressServer.start()` validates `self.host` via `is_loopback_host()`.
- **Enforcement:** If `host` is `0.0.0.0`, an internal IP (e.g. `192.168.1.50`), or an external domain (`example.com`), `SecurityTraversalError` is immediately raised before socket binding.
- **Verification:** Verified in `test_non_loopback_binding_prohibited` across multiple disallowed hosts.

### 2.2 CSRF & Origin Validation
- **Mechanism:** `validate_origin()` inspects the HTTP `Origin` header on incoming requests.
- **Enforcement:**
  - Foreign origins (e.g. `https://attacker.com`, `http://malicious.evil:8765`, `http://192.168.1.1:8765`) receive HTTP 403 Forbidden.
  - Same-origin and legitimate loopback origins (`http://127.0.0.1:8765`, `http://localhost:8765`) are permitted.
  - Cross-port origins (e.g. `http://127.0.0.1:9000` targeting port `8765`) are rejected to prevent port confusion attacks.
- **Verification:** Verified in `test_csrf_origin_rejection_rules` and `test_server.py:test_origin_validation`.

### 2.3 Filesystem Traversal & Path Sandboxing
- **Static Asset Serving:** The static file server resolves all target paths relative to `static_dir` using `target_file.relative_to(static_dir.resolve())`. Any traversal (`../`, `%2e%2e`, `%00`) outside the static directory is rejected with HTTP 403 Forbidden.
- **Module Inspection API:** `/api/v1/modules/{module_id}` looks up identifiers strictly within the parsed in-memory `DependencyGraph` rather than reading raw filesystem paths from user query parameters.
- **Verification:** Verified in `test_path_traversal_forbidden`, `test_static_encoded_traversal_rejection`, and `test_static_null_byte_rejection`.

### 2.4 AST Static Extraction Isolation
- **Mechanism:** Source code parsing uses Python's standard `ast` module and `libcst`. Neither module executes code during syntax parsing.
- **Verification:** `test_ast_parsing_never_executes_code` scanned a Python file with top-level canary file creation side-effects. The static dependency was successfully extracted while the canary side-effect was never executed, confirming zero runtime code execution.

### 2.5 SQLite Cache Security & Self-Healing
- **Parameterized SQL:** All queries in `SqliteCacheStore` use parameterized `?` placeholders, eliminating SQL injection.
- **Corrupt DB Recovery:** If `.buttress_cache/metadata.sqlite3` is corrupted by ungraceful termination or bad bytes, `CacheManager._recover_corrupt_cache()` safely unlinks the damaged database, releases file locks, and falls back to a clean cold scan without crashing.
- **Verification:** Verified in `test_corrupt_sqlite_file_detection` and `test_cache_manager_self_healing_recovery`.

---

## 3. Security Compliance Sign-off

- [x] Zero external network binding allowed (strictly loopback).
- [x] Cross-origin requests from external domains rejected (403 Forbidden).
- [x] Filesystem traversal attempts rejected (403 Forbidden).
- [x] Static parsing verified non-executing.
- [x] Parameterized SQL cache queries with automated recovery.

**Pillar 4 Security Audit Status: PASSED.**

