"""Domain and application models for the Architecture Auto-Remediation Engine.

Defines fixability classification, file edits, diff representation,
transactions, and verification outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Optional


class FixabilityStatus(str, Enum):
    """Classification of whether and how an architectural violation can be remediated."""

    AUTOMATIC = "automatic"
    REQUIRES_INPUT = "requires_input"
    MANUAL = "manual"
    BLOCKED = "blocked"


class SafetyClassification(str, Enum):
    """Risk and safety evaluation of a proposed transformation."""

    SAFE = "safe"
    POTENTIAL_SIDE_EFFECTS = "potential_side_effects"
    POTENTIAL_BEHAVIORAL_CHANGE = "potential_behavioral_change"
    REQUIRES_ATTENTION = "requires_attention"


class RemediationScope(str, Enum):
    """Scope filter for remediation operations."""

    VIOLATION = "violation"
    FILE = "file"
    MODULE = "module"
    CONTRACT = "contract"
    PROJECT = "project"


class VerificationStatus(str, Enum):
    """Outcome of post-fix verification against AST, graph, and contracts."""

    SUCCESS = "success"
    PARTIAL = "partial"
    VIOLATION_REMAINS = "violation_remains"
    REGRESSION_INTRODUCED = "regression_introduced"
    PARSE_FAILURE = "parse_failure"
    FAILED = "failed"


@dataclass(frozen=True)
class FileEdit:
    """A precise, bounded source-code modification within a single file."""

    file_path: Path
    start_line: int  # 1-indexed
    start_col: int   # 0-indexed
    end_line: int    # 1-indexed
    end_col: int     # 0-indexed
    replacement: str
    original_text: str = ""

    def __post_init__(self) -> None:
        if self.start_line < 1:
            raise ValueError(f"start_line must be >= 1, got {self.start_line}")
        if self.start_col < 0:
            raise ValueError(f"start_col must be >= 0, got {self.start_col}")
        if self.end_line < self.start_line:
            raise ValueError(f"end_line ({self.end_line}) cannot be less than start_line ({self.start_line})")

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path.as_posix(),
            "start_line": self.start_line,
            "start_col": self.start_col,
            "end_line": self.end_line,
            "end_col": self.end_col,
            "replacement": self.replacement,
            "original_text": self.original_text,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FileEdit:
        return cls(
            file_path=Path(data["file_path"]),
            start_line=data["start_line"],
            start_col=data["start_col"],
            end_line=data["end_line"],
            end_col=data["end_col"],
            replacement=data["replacement"],
            original_text=data.get("original_text", ""),
        )


@dataclass(frozen=True)
class RemediationDiff:
    """Detailed diff representing proposed file changes."""

    file_path: str
    original_content: str
    modified_content: str
    unified_diff: str
    added_lines: int
    removed_lines: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "unified_diff": self.unified_diff,
            "added_lines": self.added_lines,
            "removed_lines": self.removed_lines,
        }


@dataclass(frozen=True)
class RemediationOption:
    """An explicit remediation choice for REQUIRES_INPUT proposals."""

    id: str
    label: str
    description: str
    edits: tuple[FileEdit, ...] = field(default_factory=tuple)
    target_module: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "edits": [e.to_dict() for e in self.edits],
            "target_module": self.target_module,
        }


@dataclass(frozen=True)
class RemediationProposal:
    """A proposed architectural fix for an individual finding."""

    proposal_id: str
    finding_id: str
    rule_id: str
    rule_name: str
    fixability: FixabilityStatus
    explanation: str
    safety: SafetyClassification = SafetyClassification.SAFE
    potential_side_effects: tuple[str, ...] = field(default_factory=tuple)
    file_path: Optional[str] = None
    source_hash_before: str = ""
    edits: tuple[FileEdit, ...] = field(default_factory=tuple)
    diff: Optional[RemediationDiff] = None
    options: tuple[RemediationOption, ...] = field(default_factory=tuple)
    blocked_reason: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "proposal_id": self.proposal_id,
            "finding_id": self.finding_id,
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "fixability": self.fixability.value,
            "explanation": self.explanation,
            "safety": self.safety.value,
            "potential_side_effects": list(self.potential_side_effects),
            "file_path": self.file_path,
            "source_hash_before": self.source_hash_before,
            "edits": [e.to_dict() for e in self.edits],
            "diff": self.diff.to_dict() if self.diff else None,
            "options": [opt.to_dict() for opt in self.options],
            "blocked_reason": self.blocked_reason,
        }


@dataclass(frozen=True)
class RemediationPlan:
    """A collection of remediation proposals evaluated for a given scope."""

    plan_id: str
    created_at: float
    scope: RemediationScope
    proposals: tuple[RemediationProposal, ...] = field(default_factory=tuple)
    conflicts: tuple[str, ...] = field(default_factory=tuple)

    @property
    def has_conflicts(self) -> bool:
        return len(self.conflicts) > 0

    @property
    def eligible_proposals(self) -> tuple[RemediationProposal, ...]:
        """Proposals eligible for automatic or one-click application."""
        return tuple(
            p for p in self.proposals
            if p.fixability == FixabilityStatus.AUTOMATIC and p.edits and not p.blocked_reason
        )

    @property
    def safe_eligible_proposals(self) -> tuple[RemediationProposal, ...]:
        """Proposals eligible for automatic application without behavioral risk."""
        return tuple(
            p for p in self.eligible_proposals
            if p.safety == SafetyClassification.SAFE
        )

    @property
    def review_required_proposals(self) -> tuple[RemediationProposal, ...]:
        """Proposals requiring user attention or explicit review."""
        return tuple(
            p for p in self.eligible_proposals
            if p.safety != SafetyClassification.SAFE
        )

    @property
    def total_files(self) -> int:
        files = {p.file_path for p in self.eligible_proposals if p.file_path}
        return len(files)

    @property
    def total_violations(self) -> int:
        return len(self.eligible_proposals)

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "created_at": self.created_at,
            "scope": self.scope.value,
            "total_proposals": len(self.proposals),
            "eligible_proposals_count": len(self.eligible_proposals),
            "safe_eligible_proposals_count": len(self.safe_eligible_proposals),
            "total_files": self.total_files,
            "has_conflicts": self.has_conflicts,
            "conflicts": list(self.conflicts),
            "proposals": [p.to_dict() for p in self.proposals],
        }


@dataclass
class VerificationResult:
    """Outcome of post-fix verification against AST, graph, and contracts."""

    status: VerificationStatus
    target_violations_resolved: list[str] = field(default_factory=list)
    target_violations_remaining: list[str] = field(default_factory=list)
    new_violations: list[dict[str, Any]] = field(default_factory=list)
    message: str = ""

    @property
    def passed(self) -> bool:
        return self.status == VerificationStatus.SUCCESS

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "passed": self.passed,
            "target_violations_resolved": self.target_violations_resolved,
            "target_violations_remaining": self.target_violations_remaining,
            "new_violations_count": len(self.new_violations),
            "new_violations": self.new_violations,
            "message": self.message,
        }


@dataclass
class TransactionRecord:
    """Persistent audit trail for an executed remediation operation."""

    tx_id: str
    timestamp: float
    scope: str
    applied_proposals: list[dict[str, Any]]
    modified_files: list[str]
    file_hashes_before: dict[str, str]
    file_hashes_after: dict[str, str]
    backup_path: Optional[str] = None
    rolled_back: bool = False
    verification: Optional[dict[str, Any]] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "tx_id": self.tx_id,
            "timestamp": self.timestamp,
            "scope": self.scope,
            "applied_proposals_count": len(self.applied_proposals),
            "applied_proposals": self.applied_proposals,
            "modified_files": self.modified_files,
            "file_hashes_before": self.file_hashes_before,
            "file_hashes_after": self.file_hashes_after,
            "backup_path": self.backup_path,
            "rolled_back": self.rolled_back,
            "verification": self.verification,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TransactionRecord:
        if not isinstance(data, dict):
            raise ValueError("TransactionRecord payload must be a JSON object.")

        tx_id = data["tx_id"]
        timestamp = data["timestamp"]
        scope = data["scope"]
        applied_proposals = data.get("applied_proposals", [])
        modified_files = data.get("modified_files", [])
        file_hashes_before = data.get("file_hashes_before", {})
        file_hashes_after = data.get("file_hashes_after", {})
        backup_path = data.get("backup_path")
        rolled_back = data.get("rolled_back", False)
        verification = data.get("verification")

        if not isinstance(tx_id, str) or not tx_id:
            raise ValueError("TransactionRecord 'tx_id' must be a non-empty string.")
        if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
            raise ValueError("TransactionRecord 'timestamp' must be a number.")
        if not isinstance(scope, str):
            raise ValueError("TransactionRecord 'scope' must be a string.")
        if not isinstance(applied_proposals, list):
            raise ValueError("TransactionRecord 'applied_proposals' must be a list.")
        if not isinstance(modified_files, list) or not all(
            isinstance(path, str) for path in modified_files
        ):
            raise ValueError("TransactionRecord 'modified_files' must be a list of strings.")
        if not isinstance(file_hashes_before, dict) or not all(
            isinstance(k, str) and isinstance(v, str)
            for k, v in file_hashes_before.items()
        ):
            raise ValueError(
                "TransactionRecord 'file_hashes_before' must be a mapping of string paths to hashes."
            )
        if not isinstance(file_hashes_after, dict) or not all(
            isinstance(k, str) and isinstance(v, str)
            for k, v in file_hashes_after.items()
        ):
            raise ValueError(
                "TransactionRecord 'file_hashes_after' must be a mapping of string paths to hashes."
            )
        if backup_path is not None and not isinstance(backup_path, str):
            raise ValueError("TransactionRecord 'backup_path' must be a string or null.")
        if not isinstance(rolled_back, bool):
            raise ValueError("TransactionRecord 'rolled_back' must be a boolean.")
        if verification is not None and not isinstance(verification, dict):
            raise ValueError("TransactionRecord 'verification' must be a mapping or null.")

        modified_set = set(modified_files)
        after_set = set(file_hashes_after.keys())
        if modified_set != after_set:
            missing_hashes = sorted(modified_set - after_set)
            extra_hashes = sorted(after_set - modified_set)
            raise ValueError(
                "TransactionRecord path-set mismatch between 'modified_files' and "
                f"'file_hashes_after' (missing_hashes={missing_hashes}, "
                f"extra_hashes={extra_hashes})."
            )

        return cls(
            tx_id=tx_id,
            timestamp=float(timestamp),
            scope=scope,
            applied_proposals=applied_proposals,
            modified_files=modified_files,
            file_hashes_before=file_hashes_before,
            file_hashes_after=file_hashes_after,
            backup_path=backup_path,
            rolled_back=rolled_back,
            verification=verification,
        )
