# Domain Entities and State Relationships

This document describes the core domain models, persistence artifacts, and relationships modeled inside Buttress.

## 1. Entity Relationship Diagram

```mermaid
erDiagram
    PROJECT ||--|| BUTTRESS_CONFIG : "configured by"
    PROJECT ||--o| BASELINE : "filters findings with"
    PROJECT ||--o{ TRANSACTION_RECORD : "logs remediation history"
    BUTTRESS_CONFIG ||--o{ CONTRACT_DEFINITION : "declares"
    BUTTRESS_CONFIG ||--o{ MODULE_POLICY : "declares boundaries"
    BUTTRESS_CONFIG ||--o{ WORKSPACE_CONFIG : "defines monorepo workspaces"

    SCAN_RESULT ||--|| DEPENDENCY_GRAPH : "produces"
    DEPENDENCY_GRAPH ||--o{ MODULE_NODE : "contains"
    DEPENDENCY_GRAPH ||--o{ DEPENDENCY_EDGE : "connects via"
    DEPENDENCY_EDGE ||--o{ IMPORT_STATEMENT : "backed by AST sites"

    EVALUATION_SUMMARY ||--o{ FINDING : "aggregates"
    CONTRACT_DEFINITION ||--o{ FINDING : "emits when violated"
    FINDING ||--o{ INLINE_SUPPRESSION : "suppressed by"
    FINDING ||--o| REMEDIATION_PROPOSAL : "matched to"

    REMEDIATION_PLAN ||--o{ REMEDIATION_PROPOSAL : "groups"
    REMEDIATION_PROPOSAL ||--o{ FILE_EDIT : "specifies CST edits"
    TRANSACTION_RECORD ||--o| VERIFICATION_RESULT : "recorded with"
```

## 2. Core Entities

### Configuration and Policy Entities (`src/buttress/configuration/models.py`, `src/buttress/domain/policy.py`)

- **ButtressConfig:** Root Pydantic model holding `source_roots`, `project_packages`, `exclude_patterns`, `strict`, `include_type_checking`, `include_external`, `treat_warnings_as_errors`, `cache_dir`, `plugins`, `contracts`, `modules`, `profiles`, `workspaces`, `deprecated_dependencies`, and `baseline_file`.
- **ModulePolicy / ModuleConfig:** Explicit per-module boundary rules specifying `path`, `depends_on`, `cannot_depend_on`, `visibility`, `interface`, `strict`, `domain`, and `deprecated_dependencies`.
- **WorkspaceConfig:** Monorepo sub-project slice with `name`, `path`, `packages`, and `source_roots`.

### Graph Entities (`src/buttress/domain/module.py`, `src/buttress/domain/graph.py`)

- **ModuleId:** Dotted Python module identifier (for example `ecommerce.services.order`).
- **SourceLocation:** File path, 1-based line number, and optional column offset.
- **ImportStatement:** Parsed AST/LibCST import record (`source_module`, `target_module`, `imported_names`, `kind` (`import` or `from_import`), `is_type_checking`, `is_dynamic`, and `location`).
- **DependencyEdge:** Directed graph edge `(importer, imported)` with call-site details and cycle membership metadata.
- **DependencyGraph:** Directed graph providing afferent (`Ca`) and efferent (`Ce`) counts, instability `I = Ce / (Ca + Ce)`, shortest path queries, transitive downstream computation, and cycle detection.

### Compliance and Baseline Entities (`src/buttress/domain/finding.py`, `src/buttress/domain/baseline.py`, `src/buttress/domain/suppression.py`)

- **Finding:** Deterministic violation record with stable fingerprint `id`, `rule_name`, `contract_type`, `severity` (`error`, `warning`, `info`), `message`, `location`, `import_chain`, `is_suppressed`, `suppression_reason`, and optional `details`.
- **InlineSuppression:** Parsed `# buttress: ignore[rule]` comment mapped to file and line numbers.
- **Baseline:** JSON document (`buttress.baseline.json`) tracking fingerprinted `Finding` entries keyed for regression detection (`BaselineComparisonResult` splits findings into `new_violations`, `existing_violations`, and `resolved_violations`).

### Remediation Entities (`src/buttress/remediation/models.py`)

- **FileEdit:** Concrete replacement range (`start_line`, `end_line`, `original_code`, `replacement_code`) verified against SHA-256 content hashes.
- **RemediationProposal:** Candidate fix linked to a `finding_id` with `rule_id`, `fixability` (`automatic`, `requires_input`, `manual_only`, `blocked`), `safety` (`safe`, `review_recommended`, `destructive`), `edits`, unified `DiffResult`, and `blocked_reason`.
- **RemediationPlan:** Aggregated set of proposals scoped to `project`, `file`, `contract`, or `violation`.
- **TransactionRecord:** Persistent JSON entry stored in `.buttress/remediation_history.json` storing `tx_id`, `timestamp`, `scope`, `applied_proposals`, `modified_files`, `file_hashes_before`, `file_hashes_after`, `backup_path` (mirrored snapshots under `.buttress/backups/<tx_id>/`), `rolled_back`, and `verification`.
