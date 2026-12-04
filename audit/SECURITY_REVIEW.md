# Security Review

## 1. Issues Verified Through Executable Reproduction
- **#104 (`P2`, reassessed from `P1`):** `validate_host()` (`src/buttress/server/security.py:79-94`) accepts userinfo (`evil.com@127.0.0.1:<port>`) and path/query/fragment suffixes (`127.0.0.1:<port>/evil`). Verified both in unit calls and via real `http.client.HTTPConnection` requests to `ButtressServer` returning HTTP `200 OK`. Reassessed to **P2** because modern browsers normalize `Host` headers and do not emit userinfo/path suffixes in `Host` (exploitable via raw HTTP clients rather than a demonstrated browser exploit).
- **#118 (`P3`):** `buttress show` (`src/buttress/cli/commands/show_cmd.py:44-48`) maps `SecurityTraversalError` to exit code `3` ("Configuration Error") instead of `5` ("Operational Error"). Reproduced via CLI (`plugins = ["../outside.py"]`).

## 2. Issues Identified Through Source Inspection + Mocked Failure
- **#105 (`P2`):** `path_utils.normalize_path()` (`src/buttress/utils/path_utils.py:16-28`) returns un-normalized `Path(path)` with `..` segments when `Path.resolve()` raises `OSError` or `RuntimeError`. Confirmed via `unittest.mock.patch.object(Path, "resolve", side_effect=OSError("ELOOP"))` that `is_safe_subpath(base / ".." / "outside.py", base)` returns `True`; real OS `ELOOP` exploitation on a sensitive caller was not triggered on Windows.

## 3. Security Controls Inspected / Covered by Existing Tests (Not Newly Exploit-Tested in This Audit)
- Loopback binding (`127.0.0.1`, `localhost`, `::1`), `validate_origin()` CSRF checks, CSP headers, static asset sandboxing (`static_dir`), manifest `-r` traversal containment, backup path containment, and Git `-` flag injection protection.

## 4. Areas Not Tested
- Live browser cross-origin / DNS-rebinding exploitation against `ButtressServer`.
- Real POSIX `ELOOP` symlink-loop handling inside `is_safe_subpath()` callers.
