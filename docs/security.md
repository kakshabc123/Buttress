# Security Architecture and Hardening Controls

Buttress performs offline static analysis against local repositories and serves an optional local web dashboard. This document details the threat model and enforced security boundaries.

## 1. Local HTTP Server Security (`buttress show`)

| Control | Implementation | Purpose |
| --- | --- | --- |
| Loopback Bind Restriction | `is_loopback_host()` (`src/buttress/server/security.py`) | Refuses non-loopback bind addresses (`127.0.0.1`, `localhost`, `::1` only). |
| DNS Rebinding Protection | `validate_host()` (`src/buttress/server/server.py`) | Rejects incoming HTTP requests whose `Host` header does not resolve to a loopback hostname matching the bound port with HTTP `403`. |
| CSRF Origin Enforcement | `validate_origin()` | Rejects requests bearing an `Origin` header from any non-loopback host or mismatched port with HTTP `403`. |
| Strict CORS Preflight | `Router.dispatch` (`src/buttress/server/router.py`) | Never emits wildcard `Access-Control-Allow-Origin: *` on `OPTIONS`; echoes validated loopback `Origin` with `Vary: Origin`. |
| Security Response Headers | `ButtressRequestHandler._send_response` | Sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and a strict `Content-Security-Policy` (`default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'`). |
| Payload Size Ceiling | `_handle_request` | Rejects HTTP request bodies exceeding 10 MB with `413 PAYLOAD_TOO_LARGE` and malformed `Content-Length` headers with `400`. |
| API Concurrency Serialization | `ButtressThreadingServer.api_lock` | Serializes concurrent API mutations to prevent race conditions on `buttress.toml` and `.buttress/` artifacts. |

## 2. Filesystem Sandboxing and Path Traversal Controls

- **Static Asset Serving:** `_serve_static` normalizes URL paths, blocks null bytes, and resolves paths strictly inside `src/buttress/server/static/` via `verify_sandbox_path`.
- **Document Reader (`GET /api/v1/docs/{doc_id}`):** Serves only files registered in the static `DOC_CATALOG` allowlist (`src/buttress/server/api/metadata.py`). Arbitrary relative file paths are rejected.
- **External Dependency Manifest Lookup:** `Project.check_external_dependencies` validates custom `manifest_path` values via `Path.relative_to(project.root)`, raising `SecurityTraversalError` (mapped to HTTP `403` in the API).
- **Remediation File Access & Rollback:** `TransactionManager._resolve_safe_path` restricts both modified source paths and transaction `backup_path` locations strictly inside `project_root`.

## 3. Subprocess and Plugin Safety

- **VCS Subprocess Execution (`GitAdapter`):** Calls `git` using explicit argument arrays (`shell=False`) and validates `base_ref`/`head_ref` via `_validate_git_ref`, rejecting empty references, null bytes, and flag-like prefixes starting with `-` (preventing argument injection such as `--output=...`).
- **Safe TOML Mutation:** Configuration updates (`PUT /api/v1/settings`, contract CRUD, and `buttress sync`) validate schema keys against an explicit editable allowlist and patch `buttress.toml` via comment-preserving atomic writes rather than arbitrary code execution.
- **Plugin Loading (`PluginLoader`):** Loads custom contracts (`buttress.contracts`) and remediation rules (`buttress.remediations`) strictly from explicit user-configured paths or installed package entry points in `buttress.toml`.

## 4. Reporting Security Issues

If you discover a security vulnerability in Buttress, please contact the maintainer directly at `ravaniviraj@gmail.com` or open a private advisory report via the repository at `https://github.com/v3ravani`.
