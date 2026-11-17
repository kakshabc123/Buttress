# BUTTRESS — ADVERSARIAL SECURITY VERIFICATION & AUDIT REPORT

**Document Purpose:** Complete evidence-backed security audit of Buttress local HTTP server, API endpoints, and filesystem sandbox.  
**Canonical Source Reference:** [`docs/audit/feature_audit.md`](file:///c:/Users/ravan/buttress/docs/audit/feature_audit.md)  
**Audited Commit SHA:** `30edb0c6aab8daa2bd83e1afc99e092f053b44cb`  

---

## 1. Security Architecture & Threat Model

Buttress runs a local HTTP server (`buttress show` / `buttress serve`) designed for single-developer visual architecture analysis. Because it runs locally on developer workstations, it is potentially exposed to:
1. **Cross-Site Request Forgery (CSRF):** Malicious external websites sending cross-origin requests to `http://127.0.0.1:8765`.
2. **DNS Rebinding Attacks:** Attacker-controlled domains resolving to `127.0.0.1` to bypass same-origin policies.
3. **Remote Network Access:** Accidental exposure on LAN or public interfaces (`0.0.0.0`).
4. **Path Traversal Attacks:** Reading sensitive local files (`/etc/passwd`, Windows registry) via HTTP static asset endpoints.
5. **Configuration Corruption & Race Conditions:** Concurrent updates corrupting `buttress.toml`.

---

## 2. Adversarial Security Verification Results (10/10 Executed)

All 10 adversarial security attacks were executed against the live server and filesystem in `scratch/verify_security.py`:

| Attack Scenario | Attack Payload / Vector | Expected Behavior | Actual Behavior | Result | Evidence |
|:---:|---|---|---|:---:|---|
| **1. Host Header Validation** | Non-loopback interface `192.168.1.5` in server initialization | Raise `SecurityTraversalError` before socket bind | Raised `SecurityTraversalError` immediately; bind blocked | **PASS** | `verify_security.py:75` |
| **2. DNS Rebinding** | `Origin: http://rebound.attacker.com:8765` pointing to 127.0.0.1 | Reject cross-origin request with HTTP 403 Forbidden | Server returned HTTP 403 Forbidden | **PASS** | `verify_security.py:90` |
| **3. Origin Validation** | `Origin: https://evil-attacker.com` and wrong port `:9999` | Reject unauthorized origins with HTTP 403 Forbidden | Server returned HTTP 403 Forbidden | **PASS** | `verify_security.py:105` |
| **4. Path Traversal** | `GET /../../buttress.toml` and encoded `/%2e%2e%2f` | Reject directory traversal with HTTP 403 Forbidden | Server returned HTTP 403 Forbidden | **PASS** | `verify_security.py:135` |
| **5. Null Byte Injection**| `GET /index.html%00.png` | Reject null byte path injection with HTTP 400 | Server returned HTTP 400 Bad Request | **PASS** | `verify_security.py:155` |
| **6. Symlink Traversal** | Accessing path outside project root sandbox | Raise `SecurityTraversalError` via `verify_sandbox_path` | Raised `SecurityTraversalError`; traversal blocked | **PASS** | `verify_security.py:165` |
| **7. Unexpected HTTP Methods** | `POST` request to static file endpoint `/index.html` | Reject method with HTTP 405 Method Not Allowed | Server returned HTTP 405 Method Not Allowed | **PASS** | `verify_security.py:175` |
| **8. Malformed & Oversized Bodies** | Malformed JSON `{"bad": ` and 10MB payload | Reject with HTTP 400; no crash or unhandled traceback | Server returned HTTP 400 Bad Request | **PASS** | `verify_security.py:190` |
| **9. Interrupted Persistence** | Pending `.tmp` file simulating interrupted write | Target `buttress.toml` preserved unchanged | Target `buttress.toml` completely unaffected | **PASS** | `verify_security.py:240` |
| **10. Corrupted Configuration** | Syntactically invalid `buttress.toml` syntax | Catch `ConfigurationError` and terminate gracefully | Caught `ConfigurationError`; user-friendly diagnostic emitted | **PASS** | `verify_security.py:255` |

---

## 3. Documented Security Findings & Runtime Observations

### Finding 1: Windows File Locking Contention on Concurrent Writes
- **Observation:** When 10–20 threads simultaneously call `Project.save_contracts()`, multiple threads attempt to open the static `buttress.tmp` filename simultaneously. On Windows, this triggers `PermissionError: [WinError 32] The process cannot access the file because it is being used by another process`.
- **Impact:** While the primary `buttress.toml` file is never corrupted (atomic `.tmp` replacement preserves file integrity), concurrent write operations from multiple client tabs or parallel processes can fail on Windows.
- **Remediation Recommendation (Stage 3):** Use `tempfile.NamedTemporaryFile(dir=cfg_file.parent, delete=False)` or serialize `save_contracts` behind an internal `threading.Lock()`.

### Finding 2: CLI Entrypoint Exception Exit Code Mapping
- **Observation:** In `pyproject.toml`, the console script is registered as `buttress = "buttress.cli.entrypoint:cli"`. When a `ConfigurationError` occurs, Click handles the uncaught exception and terminates with exit code 1. The wrapper `main()` in `entrypoint.py` maps `ConfigurationError` to exit code 3 per `CLI.md`.
- **Impact:** Direct command-line executions exit with code 1 rather than 3 on configuration syntax errors.
- **Remediation Recommendation:** Change `pyproject.toml` script entrypoint to `buttress = "buttress.cli.entrypoint:main"` in `v0.2.0` release.
