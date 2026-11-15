"""Analysis Layer for Buttress.

Provides source discovery, AST extraction, import classification, resolution,
public interface analysis, and project scanning.
"""

from buttress.analysis.discovery import (
    SourceInventoryScanner,
    compute_file_sha256,
)
from buttress.analysis.external import (
    ExternalDependencyResolver,
    get_distribution_map,
)
from buttress.analysis.extractor import (
    extract_inline_suppressions,
    extract_source_imports,
)
from buttress.analysis.interfaces import extract_public_interface
from buttress.analysis.resolver import ImportResolver
from buttress.analysis.scanner import (
    ProjectScanner,
    ScanResult,
)
from buttress.analysis.stdlib import is_stdlib_module

__all__ = [
    # Discovery & Hashes
    "SourceInventoryScanner",
    "compute_file_sha256",
    # Classifiers
    "is_stdlib_module",
    "ExternalDependencyResolver",
    "get_distribution_map",
    # Extraction
    "extract_source_imports",
    "extract_inline_suppressions",
    "extract_public_interface",
    # Resolution & Scanning
    "ImportResolver",
    "ProjectScanner",
    "ScanResult",
]

