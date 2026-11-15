"""Global pytest fixtures and test configuration for Buttress."""

from pathlib import Path

import pytest

from buttress.domain.graph import DependencyGraph, ImportSite
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import (
    Module,
    ModuleId,
    Project,
    SourceFile,
    SourceLocation,
    SourceRoot,
)


@pytest.fixture
def sample_location() -> SourceLocation:
    """Fixture providing a valid SourceLocation."""
    return SourceLocation(
        file_path=Path("src/myapp/domain/model.py"),
        line=10,
        column=4,
        end_line=10,
        end_column=25,
    )


@pytest.fixture
def simple_graph() -> DependencyGraph:
    """Fixture providing a sample DependencyGraph with layered relationships:

    interfaces -> services -> domain -> infrastructure
    """
    loc1 = SourceLocation(Path("interfaces.py"), 1, 0)
    loc2 = SourceLocation(Path("services.py"), 1, 0)
    loc3 = SourceLocation(Path("domain.py"), 1, 0)

    stmts = [
        ImportStatement(
            source_module="myapp.interfaces",
            target_module="myapp.services",
            location=loc1,
            kind=ImportKind.DIRECT,
        ),
        ImportStatement(
            source_module="myapp.services",
            target_module="myapp.domain",
            location=loc2,
            kind=ImportKind.DIRECT,
        ),
        ImportStatement(
            source_module="myapp.domain",
            target_module="myapp.infrastructure",
            location=loc3,
            kind=ImportKind.DIRECT,
        ),
    ]
    return DependencyGraph.from_import_statements(stmts)


@pytest.fixture
def cyclic_graph() -> DependencyGraph:
    """Fixture providing a DependencyGraph with a cyclic dependency:

    a -> b -> c -> a
    """
    loc = SourceLocation(Path("test.py"), 1, 0)
    stmts = [
        ImportStatement(
            source_module="pkg.a",
            target_module="pkg.b",
            location=loc,
            kind=ImportKind.DIRECT,
        ),
        ImportStatement(
            source_module="pkg.b",
            target_module="pkg.c",
            location=loc,
            kind=ImportKind.DIRECT,
        ),
        ImportStatement(
            source_module="pkg.c",
            target_module="pkg.a",
            location=loc,
            kind=ImportKind.DIRECT,
        ),
    ]
    return DependencyGraph.from_import_statements(stmts)

