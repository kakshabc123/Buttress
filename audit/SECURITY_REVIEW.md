# Security Review

| Finding | Severity | Status | Issue |
| --- | --- | --- | --- |
| `validate_host()` accepts userinfo (`evil.com@127.0.0.1:8765`) and path/query/fragment suffixes (`127.0.0.1:8765/evil`) in HTTP `Host` header (`src/buttress/server/security.py:79-94`) | **P1 (High)** | Confirmed & Reproduced | **#104** |
| `path_utils.normalize_path()` falls back to un-normalized `Path(path)` with `..` segments when `resolve()` raises `OSError`/`RuntimeError`, allowing `is_safe_subpath()` to return `True` (`src/buttress/utils/path_utils.py:16-55`) | **P2 (Medium)** | Confirmed by Inspection | **#105** |
| `buttress show` maps `SecurityTraversalError` to exit code `3` instead of `5` | **P3 (Low)** | Confirmed & Reproduced | **#118** |

## Controls Verified Intact
- Loopback binding (`127.0.0.1`, `localhost`, `::1`), `validate_origin()` CSRF checks, CSP headers, static asset sandboxing (`static_dir`), manifest `-r` traversal containment, backup path containment, and Git `-` flag injection protection.
