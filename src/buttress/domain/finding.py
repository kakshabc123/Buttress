"""Normalized architectural violation findings and fingerprint computation."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from buttress.domain.module import SourceLocation


class Severity(str, Enum):
    """Severity classification for architectural findings."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    HINT = "hint"


def compute_finding_fingerprint(
    *,
    rule_name: str,
    contract_type: str,
    source_module: str,
    target_module: Optional[str] = None,
    imported_symbol: Optional[str] = None,
    relative_file_path: Optional[str] = None,
    violation_kind: Optional[str] = None,
) -> str:
    """Calculate a stable, deterministic SHA-256 fingerprint for baseline comparison.

    The fingerprint does not include transient line numbers so that edits above
    the violation do not invalidate baseline tracking.
    """
    hasher = hashlib.sha256()
    hasher.update(rule_name.strip().encode("utf-8"))
    hasher.update(b"|")
    hasher.update(contract_type.strip().encode("utf-8"))
    hasher.update(b"|")
    hasher.update(source_module.strip().encode("utf-8"))
    hasher.update(b"|")
    if target_module:
        hasher.update(target_module.strip().encode("utf-8"))
    hasher.update(b"|")
    if imported_symbol:
        hasher.update(imported_symbol.strip().encode("utf-8"))
    hasher.update(b"|")
    if relative_file_path:
        hasher.update(relative_file_path.replace("\\", "/").strip().encode("utf-8"))
    if violation_kind:
        hasher.update(b"|")
        hasher.update(violation_kind.strip().encode("utf-8"))

    return hasher.hexdigest()


@dataclass(frozen=True)
class Finding:
    """Normalized domain entity representing an architectural policy or contract violation."""

    id: str
    rule_name: str
    contract_type: str
    severity: Severity
    message: str
    location: Optional[SourceLocation] = None
    import_chain: tuple[str, ...] = field(default_factory=tuple)
    guidance: Optional[str] = None
    rationale: Optional[str] = None
    team_owner: Optional[str] = None
    fingerprint: str = ""
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.fingerprint:
            # Auto-compute fingerprint if not explicitly set
            rel_path = self.location.file_path.as_posix() if self.location else None
            fp = compute_finding_fingerprint(
                rule_name=self.rule_name,
                contract_type=self.contract_type,
                source_module=self.import_chain[0] if self.import_chain else self.id,
                target_module=self.import_chain[-1] if len(self.import_chain) > 1 else None,
                relative_file_path=rel_path,
            )
            object.__setattr__(self, "fingerprint", fp)

    @property
    def formatted_location(self) -> str:
        """Formatted file:line:col coordinate or empty string."""
        if self.location:
            return self.location.format_coordinates()
        return ""

    @property
    def source_module(self) -> str:
        """Source module initiating the import chain."""
        return self.import_chain[0] if self.import_chain else ""

    @property
    def target_module(self) -> str:
        """Target module terminating the import chain."""
        return self.import_chain[-1] if len(self.import_chain) > 1 else ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize finding to dictionary for JSON reports and SARIF conversion."""
        return {
            "id": self.id,
            "rule_name": self.rule_name,
            "contract_type": self.contract_type,
            "severity": self.severity.value,
            "message": self.message,
            "location": self.location.to_dict() if self.location else None,
            "import_chain": list(self.import_chain),
            "guidance": self.guidance,
            "rationale": self.rationale,
            "team_owner": self.team_owner,
            "fingerprint": self.fingerprint,
            "details": dict(self.details),
        }

