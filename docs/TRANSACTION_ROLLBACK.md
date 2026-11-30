# Transaction & Rollback Architecture

This document details `TransactionManager` (`src/buttress/remediation/transaction.py`)—covering path containment, stale-file detection, mirrored backups, atomic writes, history persistence, failure recovery, and rollback semantics.

Related docs: [Auto-Remediation Pipeline](REMEDIATION_PIPELINE.md), [Security Boundaries](security.md).

---

## 1. Transaction Lifecycle (`apply_plan`)

```mermaid
flowchart TD
    A["apply_plan(plan, selected_ids)"] --> B["Phase 1: Path Sandbox + SHA-256 Stale Check + Mirrored .bak + In-Memory Transform"]
    B -- "Error (StaleFileError / Transform / Traversal)" --> C["Delete orphaned tx_backup_dir & raise"]
    B -- "Success" --> D["Phase 2: Atomic Write of Modified Files"]
    D -- "Write Error" --> E["_restore_written_files() from original_bytes"]
    E -- "All Restored" --> F["Delete tx_backup_dir & raise RemediationTransactionError"]
    E -- "Restore Failed" --> G["Preserve tx_backup_dir & raise RemediationTransactionError"]
    D -- "All Written" --> H["Phase 3: _append_history(record) under file lock"]
    H -- "History Error (Corrupt / IO)" --> I["_restore_written_files() & preserve/clean backup"]
    H -- "Success" --> J["Return TransactionRecord"]
```

---

## 2. Security & Path Normalization

`TransactionManager` enforces strict containment before touching disk:

- **`_normalize_transaction_path()`:** Rejects empty paths, NUL bytes, drive-relative Windows paths (`C:foo`), and foreign Windows drive/UNC paths on POSIX hosts (`SecurityTraversalError`). Normalizes relative `\` separators cross-platform.
- **`_resolve_safe_path()` & `_canonical_relative_path()`:** Resolves target files strictly inside `project_root`.
- **`_get_backup_file_path()`:** Resolves mirrored backup snapshots (`<tx_backup_dir>/<relative_path>.bak`) strictly inside `tx_backup_dir`, rejecting symlinked or escaping paths.
- **Canonical Key Deduplication:** Groups multi-proposal edits by canonical project-relative POSIX path so mixed `./` or `\` path inputs never create duplicate backups or colliding writes.

---

## 3. Atomic Writes, Line Endings & Backups

1. **Pre-Write Snapshot:** `apply_plan()` reads exact `raw_bytes`, records `b"\r\n" in raw_bytes` (`crlf_flags`), verifies `source_hash_before` (`StaleFileError` on mismatch), and writes exact `raw_bytes` to `.buttress/backups/<tx_id>/<relative_path>.bak`.
2. **In-Memory Transformation:** Runs `SourceCodeTransformer.apply_edits()` for every file *before* mutating any file on disk. If Phase 1 fails for any file, `shutil.rmtree(tx_backup_dir, ignore_errors=True)` cleans up the unused backup directory.
3. **Atomic Write Phase:** Writes modified text (preserving original CRLF/LF endings) via `atomic_write()` (`src/buttress/utils/atomic_write.py`).

---

## 4. Failure Recovery & History Integrity

`TransactionManager` guarantees that disk state, backup snapshots, and `.buttress/remediation_history.json` never silently diverge:

| Failure Scenario | Recovery & Error Behavior |
| --- | --- |
| **Write fails mid-transaction** | `_restore_written_files()` restores every already-written file to its exact `original_bytes`. `tx_backup_dir` is deleted **only** if all files restore cleanly; if any restoration fails, `tx_backup_dir` is preserved and named in `RemediationTransactionError`. |
| **History append fails after writes** | `apply_plan()` treats `_append_history()` failure as a transaction abort: `_restore_written_files()` reverts all modified source files, cleans/preserves `tx_backup_dir` based on recovery outcome, and raises `RemediationTransactionError`. |
| **Unreadable or corrupt history on read** | `list_history()` / `_read_history_records_raw()` validates JSON object structure, `"transactions"` list type, and `TransactionRecord.from_dict()` schema; raises `RemediationTransactionError` instead of returning `[]`. |
| **Corrupt history during append** | `_append_history()` reads existing history under `locked_file_transaction(self.history_file)` without swallowing parse errors or resetting to `[]`, preserving the original file intact and rolling back source edits. |
| **History update failure (`_update_history_record`)** | Missing history file, missing `tx_id`, corrupt JSON, or write errors raise `RemediationTransactionError` instead of logging and returning success. |

---

## 5. Rollback Lifecycle (`rollback_transaction`)

1. **History & Backup Validation:** Looks up `tx_id` via `get_transaction()`, rejects already-rolled-back transactions, verifies `tx_backup_dir` resolves inside `self.backup_dir`, and verifies every `.bak` file exists and is not a symlink.
2. **Conflict Detection (`RollbackConflictError`):** Computes SHA-256 hashes of current on-disk files and compares against `record.file_hashes_after`. If a user edited the file after the transaction was applied, rollback aborts before modifying any file.
3. **Atomic Restoration & Ledger Update:**
   - Captures `pre_rollback_contents` bytes and writes `.bak` bytes via `atomic_write_bytes()`.
   - If a restoration write fails mid-rollback, `_revert_rollback_paths()` reverts already-restored files back to `pre_rollback_contents`, preserves `tx_backup_dir`, keeps `rolled_back = False`, and raises `RemediationTransactionError` listing both reverted and failed files.
   - Marks `record.rolled_back = True` and calls `_update_history_record(record)`. If history update fails, resets `record.rolled_back = False`, runs `_revert_rollback_paths()`, preserves `tx_backup_dir`, and raises `RemediationTransactionError` reporting any partial recovery failures so disk state and history never silently diverge.
4. **Service Re-Scan:** When invoked via `RemediationService.rollback()`, Buttress runs `project.scan(force=True)` and `project.check()` to report post-rollback architectural status.
