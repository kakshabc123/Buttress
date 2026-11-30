# Auto-Remediation Pipeline

This document traces the end-to-end auto-remediation pipeline in Buttress, from architectural violation detection and rule matching through conflict detection, LibCST code transformation, transactional application, and post-fix verification.

Related docs: [Transaction & Rollback Architecture](TRANSACTION_ROLLBACK.md), [Remediation Guide](remediation.md).

---

## 1. End-to-End Workflow

```mermaid
sequenceDiagram
    participant Caller as CLI / Web UI / SDK
    participant Svc as RemediationService
    participant Reg as RemediationRuleRegistry
    participant Conf as ConflictDetector
    participant Tx as TransactionManager
    participant Xform as SourceCodeTransformer
    participant Ver as PostFixVerifier

    Caller->>Svc: create_plan(findings, project, filters)
    Svc->>Reg: find_candidates(finding, project)
    Reg-->>Svc: RemediationProposal (FileEdits + SHA-256)
    Svc->>Conf: detect_conflicts(deduped_proposals)
    Conf-->>Svc: RemediationPlan (eligible vs blocked)
    Caller->>Svc: apply_plan(plan, project, selected_ids)
    Svc->>Tx: apply_plan(plan, selected_ids)
    Tx->>Xform: apply_edits(current_content, edits)
    Tx-->>Svc: TransactionRecord (backups + history)
    Svc->>Ver: verify(project, target_findings, modified_files)
    Ver-->>Svc: VerificationResult
    Svc->>Tx: _update_history_record(record)
    Svc-->>Caller: (TransactionRecord, VerificationResult)
```

---

## 2. Stage 1 — Proposal Generation (`RemediationService.create_plan`)

1. **Filtering:** `RemediationService.create_plan()` (`src/buttress/remediation/service.py`) filters incoming `Finding` objects by `file_filter`, `contract_filter`, and `rule_filter`.
2. **Rule Matching (`RemediationRuleRegistry`):**
   `find_candidates()` (`src/buttress/remediation/rules/registry.py`) queries the 6 built-in rules (`src/buttress/remediation/rules/builtin/`) and any entry-point/plugin rules:
   - `remove_unused_forbidden_import`
   - `type_checking_guard`
   - `lazy_import_wrapper`
   - `replace_with_public_facade`
   - `module_policy_deprecation`
   - `remove_stale_ignore_comment`
   When no automatic rule applies, `RemediationService.evaluate_finding()` emits a `MANUAL` guidance proposal (`manual_architectural_redesign`).
3. **Deduplication:** Removes duplicate proposals for the same `finding_id` and converges identical `AUTOMATIC` edit signatures (`(file, edits)`) produced when multiple contracts flag the same offending import.

---

## 3. Stage 2 — Conflict Detection (`ConflictDetector`)

`ConflictDetector` (`src/buttress/remediation/conflicts.py`) inspects all `FileEdit` spans (`start_line`, `start_col`, `end_line`, `end_col`) grouped by file:

- `_edits_overlap()` detects overlapping line/column ranges between any two proposals targeting the same file.
- Conflicting proposals are marked `FixabilityStatus.BLOCKED` with `blocked_reason` so `TransactionManager` never applies colliding AST edits in the same transaction.

---

## 4. Stage 3 — CST/AST Code Transformation (`SourceCodeTransformer`)

`SourceCodeTransformer` and `SemanticImportTransformer` (`src/buttress/remediation/transformer.py`) generate and apply syntax-preserving edits:

- **LibCST Helpers:** `build_import_extraction_edit()`, `remove_import()`, `wrap_in_type_checking()`, `replace_module_target()`, `transform_import_semantically()`, and `remove_ignore_comment()`.
- **Safety Guards:**
  - Respects `from __future__ import ...` placement when inserting `if TYPE_CHECKING:` blocks.
  - Handles multi-alias `import a, b` splits, semicolon-separated statements, and multiline `def` indentation.
  - Converts UTF-8 byte offsets from LibCST/AST to character columns (`_byte_col_to_char_col`).
  - `verify_replacement()` parses transformed source in memory before any disk write occurs.
- **Edit Ordering:** `SourceCodeTransformer.apply_edits()` sorts non-overlapping `FileEdit` spans in reverse source order (bottom-up) so earlier offsets remain valid.

---

## 5. Stage 4 — Transactional Application & Post-Fix Verification

1. `TransactionManager.apply_plan()` validates `source_hash_before` (raising `StaleFileError` on drift), writes mirrored `.bak` snapshots, applies edits atomically, and records history (see [Transaction & Rollback Architecture](TRANSACTION_ROLLBACK.md)).
2. `PostFixVerifier.verify()` (`src/buttress/remediation/verifier.py`):
   - **Syntax Check:** Parses every modified file with `ast.parse()` (`VerificationStatus.PARSE_FAILURE` on syntax errors).
   - **Re-Analysis:** Runs `project.scan(force=True)` and `project.check()` (plus `project.audit_contracts()` when targeting stale suppressions).
   - **Outcome Classification:** Compares `target_findings` fingerprints and `prior_findings` fingerprints to compute `resolved`, `remaining`, and `new_regressions` (`SUCCESS`, `PARTIAL`, `FAILED`, or `PARSE_FAILURE`), then persists `record.verification` via `_update_history_record(record)`.

---

## 6. Known Limitations

- Proposals with overlapping spans in the same file are blocked rather than merged sequentially; apply one proposal first, rescan, and generate a fresh plan for the remaining finding.
- Files containing dynamic constructs (`exec`, `eval`, star-import re-exports) flagged by `SemanticImportTransformer.detect_dynamic_constructs()` fall back to manual remediation guidance to avoid unsafe behavioral changes.
