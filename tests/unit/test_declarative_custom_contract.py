"""Comprehensive unit and integration tests for Generic Custom Contract Builder."""

from __future__ import annotations

from pathlib import Path
import pytest

from buttress.contracts.declarative import DeclarativeCapability, DeclarativeContract
from buttress.contracts.registry import ContractRegistry
from buttress.domain.finding import Severity, SourceLocation
from buttress.domain.graph import DependencyEdge, DependencyGraph, ImportSite


def build_test_graph() -> DependencyGraph:
    """Construct a deterministic test dependency graph."""
    modules = {
        "app.presentation.views",
        "app.presentation.controllers",
        "app.domain.user_service",
        "app.domain.order_service",
        "app.domain.bad_name",
        "app.data.db_models",
        "app.data.db_client",
        "app.billing.invoice",
        "app.auth.tokens",
        "external.raw_sql",
    }
    forward: dict[str, dict[str, DependencyEdge]] = {}

    def add_dep(src: str, tgt: str, loc: SourceLocation | None = None) -> None:
        sites = (ImportSite(location=loc),) if loc else ()
        edge = DependencyEdge(source=src, target=tgt, sites=sites)
        forward.setdefault(src, {})[tgt] = edge

    loc = SourceLocation(file_path=Path("app/presentation/views.py"), line=5, column=1)
    add_dep("app.presentation.views", "app.data.db_client", loc)
    add_dep("app.presentation.views", "app.domain.user_service")
    add_dep("app.presentation.controllers", "app.domain.order_service")
    add_dep("app.domain.user_service", "app.data.db_models")
    add_dep("app.billing.invoice", "app.auth.tokens")
    add_dep("app.domain.order_service", "external.raw_sql")

    return DependencyGraph(nodes=modules, edges=forward)


def test_declarative_forbidden_dependencies():
    graph = build_test_graph()
    contract = DeclarativeContract(
        name="NoDirectDbFromPresentation",
        capability=DeclarativeCapability.FORBIDDEN_DEPENDENCIES.value,
        source_pattern="app.presentation.*",
        forbidden_pattern="app.data.*",
        allow_indirect=True,
    )
    result = contract.evaluate(graph)
    assert not result.passed
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert finding.source_module == "app.presentation.views"
    assert finding.target_module == "app.data.db_client"
    assert finding.details["capability"] == "forbidden_dependencies"


def test_declarative_forbidden_dependencies_with_exception():
    graph = build_test_graph()
    contract = DeclarativeContract(
        name="NoDirectDbWithException",
        capability=DeclarativeCapability.FORBIDDEN_DEPENDENCIES.value,
        source_pattern="app.presentation.*",
        forbidden_pattern="app.data.*",
        allow_indirect=True,
        exceptions=["app.presentation.views -> app.data.db_client"],
    )
    result = contract.evaluate(graph)
    assert result.passed
    assert len(result.findings) == 0


def test_declarative_allowed_dependencies():
    graph = build_test_graph()
    # Presentation may only depend on app.domain.*
    contract = DeclarativeContract(
        name="PresentationAllowedOnlyDomain",
        capability=DeclarativeCapability.ALLOWED_DEPENDENCIES.value,
        source_pattern="app.presentation.*",
        allowed_targets=["app.domain.*"],
    )
    result = contract.evaluate(graph)
    assert not result.passed
    # Views imports db_client which is NOT in app.domain.*
    assert any(f.target_module == "app.data.db_client" for f in result.findings)
    assert all(f.details["capability"] == "allowed_dependencies" for f in result.findings)


def test_declarative_max_dependency_limit():
    graph = build_test_graph()
    # Limit outgoing dependencies of app.presentation.views (which has 2: db_client and user_service) to 1
    contract = DeclarativeContract(
        name="MaxEfferentPresentation",
        capability=DeclarativeCapability.MAX_DEPENDENCY_LIMIT.value,
        module_pattern="app.presentation.views",
        metric="efferent",
        max_count=1,
    )
    result = contract.evaluate(graph)
    assert not result.passed
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert finding.source_module == "app.presentation.views"
    assert finding.details["count"] == 2
    assert finding.details["max_count"] == 1


def test_declarative_naming_convention():
    graph = build_test_graph()
    contract = DeclarativeContract(
        name="ServicesNamingStandard",
        capability=DeclarativeCapability.NAMING_CONVENTION.value,
        module_pattern="app.domain.*",
        required_suffix="_service",
    )
    result = contract.evaluate(graph)
    assert not result.passed
    # app.domain.bad_name does not end in _service
    violations = [f for f in result.findings if f.source_module == "app.domain.bad_name"]
    assert len(violations) == 1
    assert "missing suffix '_service'" in violations[0].message


def test_declarative_module_ownership():
    graph = build_test_graph()
    # app.billing.* belongs to billing team, app.auth.* belongs to auth team
    contract = DeclarativeContract(
        name="TeamBoundaries",
        capability=DeclarativeCapability.MODULE_OWNERSHIP.value,
        ownership_map={
            "app.billing.*": "billing_team",
            "app.auth.*": "auth_team",
        },
        disallow_cross_boundary=True,
    )
    result = contract.evaluate(graph)
    assert not result.passed
    # billing.invoice depends on auth.tokens without authorization
    violations = [f for f in result.findings if f.details.get("capability") == "module_ownership"]
    assert len(violations) == 1
    assert violations[0].source_module == "app.billing.invoice"
    assert violations[0].target_module == "app.auth.tokens"

    # If cross boundary is explicitly permitted
    contract_allowed = DeclarativeContract(
        name="TeamBoundariesPermitted",
        capability=DeclarativeCapability.MODULE_OWNERSHIP.value,
        ownership_map={
            "app.billing.*": "billing_team",
            "app.auth.*": "auth_team",
        },
        disallow_cross_boundary=True,
        allowed_cross_boundary=["billing_team -> auth_team"],
    )
    assert contract_allowed.evaluate(graph).passed


def test_declarative_restricted_imports():
    graph = build_test_graph()
    contract = DeclarativeContract(
        name="NoRawSqlImports",
        capability=DeclarativeCapability.RESTRICTED_IMPORTS.value,
        restricted_targets=["external.raw_sql"],
        allowed_importers=["app.data.*"],
    )
    result = contract.evaluate(graph)
    assert not result.passed
    # order_service imports external.raw_sql and is not in allowed_importers
    assert any(f.source_module == "app.domain.order_service" and f.target_module == "external.raw_sql" for f in result.findings)


def test_declarative_validation_errors():
    with pytest.raises(ValueError, match="unsupported capability"):
        DeclarativeContract(name="BadCap", capability="invalid_magic_capability")

    with pytest.raises(ValueError, match="forbidden_dependencies.*requires"):
        DeclarativeContract(name="BadForbidden", capability="forbidden_dependencies")

    with pytest.raises(ValueError, match="max_dependency_limit.*requires.*max_count"):
        DeclarativeContract(name="BadMax", capability="max_dependency_limit")

    with pytest.raises(ValueError, match="naming_convention.*requires at least one"):
        DeclarativeContract(name="BadNaming", capability="naming_convention")


def test_contract_registry_declarative_builder():
    registry = ContractRegistry()
    assert registry.is_registered("custom")
    assert registry.is_registered("declarative")

    meta = registry.get_metadata("custom")
    assert meta is not None
    assert meta.source == "custom_builder"
    assert "capability" in meta.optional_fields

    # Build contract via create_contract
    c = registry.create_contract({
        "name": "CustomMaxDeps",
        "type": "custom",
        "capability": "max_dependency_limit",
        "module_pattern": "app.*",
        "metric": "efferent",
        "max_count": 10,
    })
    assert isinstance(c, DeclarativeContract)
    assert c.name == "CustomMaxDeps"
    assert c.capability == "max_dependency_limit"
    assert c.max_count == 10
