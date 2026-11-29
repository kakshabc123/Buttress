# Automated Remediation Engine

Buttress includes a Concrete Syntax Tree (LibCST) auto-remediation engine that proposes exact, comment-preserving source transformations, verifies fixes against project contracts, and logs atomic backups for reversible rollback.

## 1. Built-in Remediation Rules

Registered automatically by `RemediationService` (`src/buttress/remediation/service.py`):

| Rule ID | Class | Behavior |
| --- | --- | --- |
| `remove_unused_forbidden_import` | `RemoveUnusedForbiddenImportRule` | Removes an import violating a contract when static reference analysis confirms the imported symbol is unused in the file. |
| `wrap_type_checking_guard` | `WrapTypeCheckingGuardRule` | Moves type-annotation-only violating imports behind `if TYPE_CHECKING:` (adding `from typing import TYPE_CHECKING` if absent) when `include_type_checking = false` or runtime decoupling applies. |
| `replace_with_public_facade` | `ReplaceWithPublicFacadeRule` | Rewrites imports reaching into a package's private submodules to import through the declared public facade module. |
| `module_policy_deprecation` | `ModulePolicyDeprecationRule` | Generates guided remediation or migration notes for deprecated dependencies declared in module policies. |
| `lazy_import_wrapper` | `LazyImportWrapperRule` | Converts module-level runtime imports involved in cycles or forbidden startup paths into scoped function-level imports where safe. |
| `remove_stale_ignore_comment` | `RemoveStaleIgnoreCommentRule` | Strips obsolete `# buttress: ignore` comments whose associated contract violation no longer triggers. |

External rules can also be registered via Python entry points under group `buttress.remediations` by subclassing `CustomRemediationRule`.

## 2. Proposal Classification and Conflict Detection

Each `RemediationProposal` is evaluated in memory using LibCST (`SourceCodeTransformer`) without touching source files:

- **Fixability (`FixabilityStatus`):** `automatic`, `requires_input`, `manual_only`, or `blocked`.
- **Safety (`SafetyClassification`):** `safe`, `review_recommended`, or `destructive`.
- **Conflict Detection (`ConflictDetector`):** Detects overlapping line ranges or multi-rule mutations touching the same file within a plan and blocks conflicting secondary edits rather than producing corrupted AST output.

## 3. Atomic Transactions and Post-Fix Verification

When applying proposals via `buttress fix` or the Web UI **Auto-Remediation** workbench:

1. **Stale Hash Protection:** `TransactionManager` checks each file's SHA-256 content hash against `source_hash_before` from the preview (`StaleFileError` aborts execution if a file changed on disk since planning).
2. **Sandbox Enforcement:** Target source paths and backup directories must resolve inside `project_root`; path traversal raises `SecurityTraversalError`.
3. **Mirrored Snapshots:** Original contents are written to `.buttress/backups/<tx_id>/<relative_path>.bak` before modifying any project files.
4. **Atomic File Replacement:** Modified AST contents are written through temporary files using `atomic_write`.
5. **Post-Fix Verification (`PostFixVerifier`):** Re-scans and re-evaluates contracts immediately after apply to confirm target violations dropped without introducing syntax or unintended regressions.
6. **Transactional Ledger:** Records metadata in `.buttress/remediation_history.json` under `locked_file_transaction`.

## 4. Undo / Rollback Workflow

Transactions can be reverted from either CLI or UI:

```bash
buttress fix --history
buttress fix --undo tx_1700000000_abcd1234
```

Before restoring backups:
- `TransactionManager.rollback_transaction` validates that `record.backup_path` resides within `project_root`.
- Each target file's current hash is compared against `record.file_hashes_after`. If the developer manually edited the file after applying the remediation, rollback aborts cleanly with `RollbackConflictError` rather than silently overwriting manual edits.
- If restoring one file in a multi-file transaction fails mid-way, previously restored files revert back to their pre-rollback snapshot cleanly.
