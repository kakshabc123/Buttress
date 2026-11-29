# Troubleshooting and Error Codes

This guide lists common error codes, diagnostic steps, and verified resolutions in Buttress.

## 1. Common Configuration and Analysis Error Codes

| Error Code | Diagnostic Meaning | Resolution |
| --- | --- | --- |
| `CFG_MISSING` | No `buttress.toml` or `[tool.buttress]` section found in the target repository. | Run `buttress init` from the repository root or pass `--config path/to/buttress.toml`. |
| `CFG_INVALID` | Syntax error in TOML or Pydantic schema validation failure (e.g., invalid `source_roots` or unknown rule type). | Run `buttress config validate` and inspect the reported field path and line error. |
| `CFG_EXTEND_NOT_FOUND` | A file referenced in `includes` cannot be opened. | Verify paths in `includes` are relative to `buttress.toml` and exist on disk. |
| `RES_UNRESOLVED` | An internal module import target could not be mapped cleanly under `strict = true`. | Verify `source_roots` and `project_packages` include all internal packages, or set `strict = false` temporarily during migration. |
| `SEC_TRAVERSAL` | A requested file path, manifest path, backup directory, or static asset escaped the project or server sandbox. | Supply relative paths inside the project root (`manifest` paths must resolve inside `project_root`). |
| `VCS_FAILED` | Git binary unavailable, path is not a Git working tree, or invalid ref name supplied. | Confirm `git status` succeeds in the repository root and verify `--base-ref` / `--head-ref` do not begin with `-`. |
| `REM_STALE_FILE` | A file changed on disk between remediation preview planning and atomic apply. | Re-run preview generation (`buttress fix` or reload the Remediation view) before applying fixes. |
| `REM_ROLLBACK_CONFLICT` | Target file hash changed after remediation was applied. | Review manual edits before overwriting; rollback refuses to clobber unrecorded edits cleanly. |

## 2. Web UI Diagnostic Steps (`buttress show`)

- **Port already in use:** Pass an explicit free port via `buttress show --port 8766`, or let port `0` auto-allocate when invoking `ButtressServer` programmatically.
- **HTTP `403` Forbidden in Browser:** Only loopback authorities (`127.0.0.1`, `localhost`, `::1`) matching the bound port are allowed in `Host` and `Origin` headers. Access the dashboard using the exact URL printed in the terminal.
- **Stale Cached Graph After Editing External Files:** Click **Scan** in the top navigation bar or run `buttress cache clear` followed by `buttress scan --force`.

## 3. Environment Health Check

Run the built-in diagnostic command at any time:

```bash
buttress doctor
```

It reports interpreter version, configuration file discovery, `git` availability, cache store status, and registered plugin entry points.
