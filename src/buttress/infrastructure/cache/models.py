"""Data models for cached file analysis metadata and graph snapshots."""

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
    source_module: str = ""
    relative_path: str = ""

    def to_import_statements(
        self,
        *,
        source_module: Optional[str] = None,
        relative_path: Optional[Path] = None,
    ) -> list[ImportStatement]:
        """Reconstruct domain ImportStatement objects from cached dictionary representation."""
        statements: list[ImportStatement] = []
        default_path = relative_path or (Path(self.relative_path) if self.relative_path else Path(self.file_path))
        for d in self.raw_imports:
            loc_data = d.get("location")
            loc = SourceLocation.from_dict(loc_data) if loc_data else SourceLocation(default_path, 1, 0)
            if relative_path is not None:
                loc = SourceLocation(
                    file_path=relative_path,
                    line=loc.line,
                    column=loc.column,
                    end_line=loc.end_line,
                    end_column=loc.end_column,
                )
            effective_source = source_module if source_module is not None else d["source_module"]
            stmt = ImportStatement(
                source_module=effective_source,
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

    def to_suppressions(
        self,
        *,
        source_module: Optional[str] = None,
        relative_path: Optional[Path] = None,
    ) -> list[Suppression]:
        """Reconstruct domain Suppression objects from cached dictionary representation."""
        results: list[Suppression] = []
        for d in self.suppressions:
            loc_data = d.get("location")
            loc = SourceLocation.from_dict(loc_data) if loc_data else None
            if loc is not None and relative_path is not None:
                loc = SourceLocation(
                    file_path=relative_path,
                    line=loc.line,
                    column=loc.column,
                    end_line=loc.end_line,
                    end_column=loc.end_column,
                )
            effective_source = source_module if source_module is not None else d["source_module"]
            raw_span = d.get("line_span")
            line_span = (int(raw_span[0]), int(raw_span[1])) if isinstance(raw_span, (list, tuple)) and len(raw_span) == 2 else None
            supp = Suppression(
                kind=SuppressionKind(d.get("kind", "inline_comment")),
                source_module=effective_source,
                target_module=d.get("target_module"),
                rule_name=d.get("rule_name"),
                location=loc,
                reason=d.get("reason"),
                expires=d.get("expires"),
                line_span=line_span,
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
        source_module: str = "",
        relative_path: Optional[Path] = None,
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
                "line_span": list(s.line_span) if s.line_span is not None else None,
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
            source_module=source_module,
            relative_path=relative_path.as_posix() if relative_path is not None else "",
        )
