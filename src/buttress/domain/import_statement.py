"""Domain entities representing Python import statements and extraction metadata.

Adheres strictly to IMPORT_DISCOVERY.md and DOMAIN LAYER design.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional

from buttress.domain.module import SourceLocation


class ImportKind(str, Enum):
    """Classification of the Python import syntax form."""

    DIRECT = "direct"                  # import foo
    FROM = "from"                      # from foo import bar
    RELATIVE = "relative"              # from . import bar, from ..sibling import baz
    DYNAMIC = "dynamic"                # importlib.import_module("foo"), __import__("foo")
    TYPE_CHECKING = "type_checking"    # if TYPE_CHECKING: ...
    LAZY = "lazy"                      # PEP 690 / lazy import loader
    CONDITIONAL = "conditional"        # if sys.version_info >= ...: import foo


@dataclass(frozen=True)
class ImportStatement:
    """A single extracted Python import statement with exact coordinates and attributes."""

    source_module: str
    target_module: str
    location: SourceLocation
    kind: ImportKind
    imported_symbol: Optional[str] = None
    alias: Optional[str] = None
    is_type_checking: bool = False
    is_lazy: bool = False
    is_dynamic: bool = False
    is_conditional: bool = False
    raw_statement: str = ""

    @property
    def is_relative(self) -> bool:
        """True if the original import used relative syntax."""
        return self.kind == ImportKind.RELATIVE or self.raw_statement.startswith(".")

    @property
    def full_target_symbol(self) -> str:
        """Full dotted path to the imported target symbol if present, else target module."""
        if self.imported_symbol:
            return f"{self.target_module}.{self.imported_symbol}"
        return self.target_module

    def to_dict(self) -> dict[str, Any]:
        """Serialize import statement to dictionary."""
        return {
            "source_module": self.source_module,
            "target_module": self.target_module,
            "imported_symbol": self.imported_symbol,
            "alias": self.alias,
            "kind": self.kind.value,
            "is_type_checking": self.is_type_checking,
            "is_lazy": self.is_lazy,
            "is_dynamic": self.is_dynamic,
            "is_conditional": self.is_conditional,
            "location": self.location.to_dict(),
            "raw_statement": self.raw_statement,
        }

