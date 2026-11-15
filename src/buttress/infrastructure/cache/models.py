"""Data models for cached file analysis metadata and graph snapshots.

Adheres strictly to ARCHITECTURE.md Section 9 and FEATURES.md Section 13.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation
from buttress.domain.suppression import Suppression, SuppressionKind


@dataclass
class CachedFileAnalysis:
    """Cached AST and extraction metadata for a single source file."""

    file_path: str
    content_hash: str
    mtime: float
    size_bytes: int
    raw_imports: list[dict[str, Any]] = field(default_factory=list)
    suppressions: list[dict[str, Any]] = field(default_factory=list)
    public_symbols: list[str] = field(default_factory=list)

    def to_import_statements(self) -> list[ImportStatement]:
        """Reconstruct domain ImportStatement objects from cached dictionary representation."""
        statements: list[ImportStatement] = []
        for d in self.raw_imports:
            loc_data = d.get("location")
            loc = SourceLocation.from_dict(loc_data) if loc_data else SourceLocation(Path(self.file_path), 1, 0)
            stmt = ImportStatement(
                source_module=d["source_module"],
                target_module=d["target_module"],
                location=loc,
                kind=ImportKind(d.get("kind", "direct")),
                imported_symbol=d.get("imported_symbol"),
                alias=d.get("alias"),
                is_type_checking=d.get("is_type_checking", False),
                is_lazy=d.get("is_lazy", False),
                is_dynamic=d.get("is_dynamic", False),
                is_conditional=d.get("is_conditional", False),
                raw_statement=d.get("raw_statement", ""),
            )
            statements.append(stmt)
        return statements

    def to_suppressions(self) -> list[Suppression]:
        """Reconstruct domain Suppression objects from cached dictionary representation."""
        results: list[Suppression] = []
        for d in self.suppressions:
            loc_data = d.get("location")
            loc = SourceLocation.from_dict(loc_data) if loc_data else None
            supp = Suppression(
                kind=SuppressionKind(d.get("kind", "inline_comment")),
                source_module=d["source_module"],
                target_module=d.get("target_module"),
                rule_name=d.get("rule_name"),
                location=loc,
                reason=d.get("reason"),
                expires=d.get("expires"),
            )
            results.append(supp)
        return results

    @classmethod
    def from_analysis(
        cls,
        file_path: Path,
        content_hash: str,
        mtime: float,
        size_bytes: int,
        raw_imports: list[ImportStatement],
        suppressions: list[Suppression],
        public_symbols: Optional[list[str]] = None,
    ) -> CachedFileAnalysis:
        """Create cache model from live domain objects."""
        imports_data = [stmt.to_dict() for stmt in raw_imports]
        supp_data = [
            {
                "kind": s.kind.value,
                "source_module": s.source_module,
                "target_module": s.target_module,
                "rule_name": s.rule_name,
                "location": s.location.to_dict() if s.location else None,
                "reason": s.reason,
                "expires": s.expires,
            }
            for s in suppressions
        ]
        return cls(
            file_path=file_path.as_posix(),
            content_hash=content_hash,
            mtime=mtime,
            size_bytes=size_bytes,
            raw_imports=imports_data,
            suppressions=supp_data,
            public_symbols=public_symbols or [],
        )
