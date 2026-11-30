"""Baseline models for gradual adoption and architectural drift tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from buttress.domain.finding import Finding


@dataclass(frozen=True)
class BaselineEntry:
    """Record of an accepted violation preserved in the baseline."""

    fingerprint: str
    rule_name: str
    contract_type: str
    source_module: str
    target_module: Optional[str]
    message: str
    relative_path: Optional[str]
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "fingerprint": self.fingerprint,
            "rule_name": self.rule_name,
            "contract_type": self.contract_type,
            "source_module": self.source_module,
            "target_module": self.target_module,
            "message": self.message,
            "relative_path": self.relative_path,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BaselineEntry:
        return cls(
            fingerprint=data["fingerprint"],
            rule_name=data["rule_name"],
            contract_type=data["contract_type"],
            source_module=data["source_module"],
            target_module=data.get("target_module"),
            message=data["message"],
            relative_path=data.get("relative_path"),
            created_at=data.get("created_at", datetime.now(timezone.utc).isoformat()),
        )


@dataclass
class BaselineComparisonResult:
    """Result of comparing current findings against an established baseline."""

    new_findings: list[Finding] = field(default_factory=list)
    resolved_entries: list[BaselineEntry] = field(default_factory=list)
    retained_findings: list[Finding] = field(default_factory=list)

    @property
    def has_new_violations(self) -> bool:
        return len(self.new_findings) > 0

    @property
    def has_drift(self) -> bool:
        return len(self.new_findings) > 0 or len(self.resolved_entries) > 0


@dataclass
class Baseline:
    """Full baseline container representing buttress.baseline.json."""

    version: str = "1.0"
    generated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    entries: dict[str, BaselineEntry] = field(default_factory=dict)
    file_path: Optional[Path] = None

    def contains(self, fingerprint: str) -> bool:
        return fingerprint in self.entries

    def compare_with_findings(
        self, findings: Sequence[Finding]
    ) -> BaselineComparisonResult:
        """Partition findings into new, retained, and resolved violations."""
        result = BaselineComparisonResult()
        seen_fingerprints: set[str] = set()

        for finding in findings:
            if finding.fingerprint in self.entries:
                result.retained_findings.append(finding)
                seen_fingerprints.add(finding.fingerprint)
            else:
                result.new_findings.append(finding)

        for fp, entry in self.entries.items():
            if fp not in seen_fingerprints:
                result.resolved_entries.append(entry)

        return result

    @classmethod
    def from_findings(
        cls, findings: Sequence[Finding], file_path: Optional[Path] = None
    ) -> Baseline:
        """Create a new baseline snapshot from current findings."""
        entries: dict[str, BaselineEntry] = {}
        now = datetime.now(timezone.utc).isoformat()

        for f in findings:
            entry = BaselineEntry(
                fingerprint=f.fingerprint,
                rule_name=f.rule_name,
                contract_type=f.contract_type,
                source_module=f.import_chain[0] if f.import_chain else f.id,
                target_module=f.import_chain[-1] if len(f.import_chain) > 1 else None,
                message=f.message,
                relative_path=f.location.file_path.as_posix() if f.location else None,
                created_at=now,
            )
            entries[f.fingerprint] = entry

        return cls(entries=entries, file_path=file_path)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "generated_at": self.generated_at,
            "violations_count": len(self.entries),
            "entries": [entry.to_dict() for entry in self.entries.values()],
        }

    @classmethod
    def from_dict(cls, data: Any, file_path: Optional[Path] = None) -> Baseline:
        if not isinstance(data, dict):
            raise ValueError(
                f"Baseline root payload must be a JSON object, got {type(data).__name__}."
            )
        raw_entries = data.get("entries", [])
        if not isinstance(raw_entries, list):
            raise ValueError(
                f"Baseline 'entries' field must be a list, got {type(raw_entries).__name__}."
            )
        entries: dict[str, BaselineEntry] = {}
        for idx, item in enumerate(raw_entries):
            if not isinstance(item, dict):
                raise ValueError(
                    f"Baseline entry at index {idx} must be an object, got {type(item).__name__}."
                )
            entries[item["fingerprint"]] = BaselineEntry.from_dict(item)
        version = data.get("version", "1.0")
        generated_at = data.get("generated_at", "")
        if not isinstance(version, str) or not isinstance(generated_at, str):
            raise ValueError("Baseline 'version' and 'generated_at' fields must be strings.")
        return cls(
            version=version,
            generated_at=generated_at,
            entries=entries,
            file_path=file_path,
        )

