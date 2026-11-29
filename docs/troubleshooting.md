# Troubleshooting and Error Reference

This guide covers typed Buttress error codes, root causes, diagnostic CLI commands, and Web UI recovery procedures.

## 1. Configuration Errors (Exit Code `3`)

### `CFG_MISSING` (No Configuration File Found)
- **Cause:** Neither `buttress.toml` nor a `[tool.buttress]` section inside `pyproject.toml` was located at `--root` or ancestor directories.
- **Diagnose:** Run `buttress doctor` or `buttress config show`.
- **Resolve:** Run `buttress init` from your repository root, or pass an explicit file via `buttress --config path/to/buttress.toml check`.

### `CFG_INVALID` / `CFG_UNKNOWN_CONTRACT_TYPE`
- **Cause:** Syntax error in TOML, duplicate contract names, missing required contract fields (for example `source_modules` missing on `forbidden`), unrecognized contract type, or nonexistent directory in `source_roots`.
- **Diagnose:** Run `buttress config validate` and inspect field error details (`buttress config schema` shows valid fields).
- **Resolve:** Fix invalid TOML structure, ensure custom plugin modules load cleanly via `plugins = [...]`, or use `buttress contracts list`.

### `CFG_EXTEND_NOT_FOUND`
- **Cause:** One or more paths listed in `includes = [...]` do not exist relative to `buttress.toml`.
- **Resolve:** Verify relative paths from the directory containing `buttress.toml`.

### Environment Variable Lockout in Web UI Settings
- **Symptom:** Saving a setting in `buttress show` -> Settings returns HTTP `400` mentioning `BUTTRESS_*`.
- **Cause:** Precedence rules place environment variables above `buttress.toml`. Mutating TOML while e.g. `BUTTRESS_STRICT=true` is exported in your shell would have no runtime effect.
- **Resolve:** Unset the overriding `BUTTRESS_*` variable in your shell environment and restart `buttress show`.

---

## 2. Analysis & Graph Errors (Exit Code `4`)

### `RES_UNRESOLVED` (Strict Import Resolution Failure)
- **Cause:** With `strict = true`, Buttress encountered a relative import or internal package reference it could not map to a file under `source_roots` / `project_packages`.
- **Diagnose:** Run `buttress scan --json` and inspect `unresolved_imports` / warnings.
- **Resolve:** Add missing packages or source directories (`source_roots = ["src", "libs"]`, `project_packages = [...]`), verify `__init__.py` structure, or temporarily set `strict = false` while auditing legacy trees.

### Stale Cached Graph After External File Changes
- **Symptom:** Graph edges or violations in UI look outdated after pulling commits or switching branches.
- **Resolve:** Click **Scan** in the Web UI header bar, or run:
  ```bash
  buttress cache clear --all
  buttress scan --force
  ```

---

## 3. Security, VCS & Remediation Errors (Exit Code `5`)

### `SEC_TRAVERSAL` / HTTP `403` in Web UI
- **Cause (Filesystem):** A requested static asset, `manifest` query parameter (`buttress check-external`), or remediation `backup_path` resolved outside its sandbox root. Pass paths relative to `project_root`.
- **Cause (HTTP Host / Origin):** Browser `Host` or `Origin` headers did not match loopback (`127.0.0.1`, `localhost`, `::1`) and the bound server port. Always open the exact `http://127.0.0.1:<port>/` URL printed by `buttress show`.

### `VCS_FAILED`
- **Cause:** `git` binary missing from `PATH`, current directory is not inside a Git working tree, or `--base-ref` / `--head-ref` began with `-` (blocked by `_validate_git_ref`).
- **Resolve:** Verify `git rev-parse --is-inside-work-tree` succeeds and pass valid revision names cleanly.

### `REM_STALE_FILE` (Apply Aborted)
- **Cause:** Source file content changed on disk between preview generation (`plan`) and execution (`apply`).
- **Resolve:** Re-run `buttress fix` (or click Refresh / reload Auto-Remediation in UI) so AST diffs compute against current source hashes.

### `REM_ROLLBACK_CONFLICT` (Undo Aborted)
- **Cause:** A source file modified by transaction `tx_id` was edited further after remediation ran (`current_sha256 != file_hashes_after`).
- **Resolve:** Inspect changes with `git diff`, commit or stash manual edits first, and revert manually if desired rather than clobbering uncommitted edits.

---

## 4. Environment Diagnostics Command

Run `buttress doctor` anytime to get a structured table checking installation version, Python runtime, config discovery, source roots, Grimp backend, cache readability, `git`, and `pytest` plugin availability.
