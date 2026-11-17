"""Unit tests for the three working example contract plugins (Milestone M10)."""

from __future__ import annotations

from pathlib import Path
import pytest

from buttress.application.contract_service import ContractService
from buttress.contracts.registry import ContractRegistry
from buttress.domain.finding import Severity
from buttress.domain.graph import DependencyGraph, ImportStatement
from buttress.domain.import_statement import ImportKind
from buttress.domain.module import SourceLocation
from buttress.plugins.loader import PluginLoader
from examples.plugins.max_dependencies import MaxDependenciesContract
from examples.plugins.module_ownership import ModuleOwnershipContract
from examples.plugins.naming_convention import NamingConventionContract


def _make_import(src: str, tgt: str) -> ImportStatement:
    """Helper to construct an ImportStatement with dummy location and direct kind."""
    loc = SourceLocation(file_path=Path(f"{src.replace('.', '/')}.py"), line=1, column=1)
    return ImportStatement(
        source_module=src,
        target_module=tgt,
        location=loc,
        kind=ImportKind.DIRECT,
    )


def test_naming_convention_contract_passing() -> None:
    """Test NamingConventionContract passes when all modules adhere to allowed suffixes."""
    imports = [
        _make_import("app.services.user_service", "app.services.auth_service"),
        _make_import("app.api.user_controller", "app.services.user_service"),
    ]
    graph = DependencyGraph.from_import_statements(imports)

    contract = NamingConventionContract(
        name="ServicesNamingRule",
        package_pattern="app.services.*",
        allowed_suffixes=("_service", "_svc"),
    )

    result = contract.evaluate(graph)
    assert result.passed is True
    assert len(result.findings) == 0


def test_naming_convention_contract_violation() -> None:
    """Test NamingConventionContract detects invalid suffixes and disallowed prefixes."""
    imports = [
        _make_import("app.services.invalid_module", "app.common"),
        _make_import("app.services._internal_service", "app.common"),
    ]
    graph = DependencyGraph.from_import_statements(imports)

    contract = NamingConventionContract(
        name="StrictServiceNames",
        package_pattern="app.services.*",
        allowed_suffixes=("_service",),
        disallowed_prefixes=("_internal",),
    )

    result = contract.evaluate(graph)
    assert result.passed is False
    assert len(result.findings) == 2

    messages = [f.message for f in result.findings]
    assert any("expected name ending in" in m for m in messages)
    assert any("prohibited prefix '_internal'" in m for m in messages)


def test_max_dependencies_contract_threshold_enforcement() -> None:
    """Test MaxDependenciesContract enforces max direct import limit."""
    imports = [
        _make_import("app.god_module", "app.dep1"),
        _make_import("app.god_module", "app.dep2"),
        _make_import("app.god_module", "app.dep3"),
        _make_import("app.god_module", "app.dep4"),
        _make_import("app.lean_module", "app.dep1"),
    ]
    graph = DependencyGraph.from_import_statements(imports)

    contract = MaxDependenciesContract(
        name="CouplingLimit",
        max_imports=2,
    )

    result = contract.evaluate(graph)
    assert result.passed is False
    assert len(result.findings) == 1
    assert result.findings[0].source_module == "app.god_module"
    assert "imports 4 modules (limit: 2)" in result.findings[0].message


def test_max_dependencies_contract_exemptions() -> None:
    """Test MaxDependenciesContract respects exempt modules."""
    imports = [
        _make_import("app.god_module", "app.dep1"),
        _make_import("app.god_module", "app.dep2"),
        _make_import("app.god_module", "app.dep3"),
    ]
    graph = DependencyGraph.from_import_statements(imports)

    contract = MaxDependenciesContract(
        name="CouplingWithExemption",
        max_imports=2,
        exempt_modules=["app.god_module"],
    )

    result = contract.evaluate(graph)
    assert result.passed is True
    assert len(result.findings) == 0


def test_module_ownership_contract_enforcement() -> None:
    """Test ModuleOwnershipContract enforces domain governance and cross-team boundaries."""
    imports = [
        # Same-team (Billing)
        _make_import("app.billing.invoice", "app.billing.models"),
        # Cross-team into shared (Allowed)
        _make_import("app.billing.invoice", "app.shared.logger"),
        # Cross-team with explicit exception (Allowed)
        _make_import("app.billing.invoice", "app.identity.client"),
        # Unauthorized cross-team (Billing -> Internal Identity, VIOLATION)
        _make_import("app.billing.service", "app.identity.internal_db"),
    ]
    graph = DependencyGraph.from_import_statements(imports)

    contract = ModuleOwnershipContract(
        name="TeamBoundaries",
        ownership_map={
            "app.billing.*": "BillingTeam",
            "app.identity.*": "IdentityTeam",
        },
        shared_packages=["app.shared.*"],
        cross_team_exceptions=["app.billing.invoice -> app.identity.client"],
    )

    result = contract.evaluate(graph)
    assert result.passed is False
    assert len(result.findings) == 1

    finding = result.findings[0]
    assert finding.source_module == "app.billing.service"
    assert finding.target_module == "app.identity.internal_db"
    assert "owned by BillingTeam" in finding.message
    assert "owned by IdentityTeam" in finding.message
    assert finding.team_owner == "IdentityTeam"


def test_load_all_example_plugins_via_loader() -> None:
    """Test loading and registering all 3 example plugin files dynamically."""
    examples_dir = Path("examples/plugins").resolve()
    registry = ContractRegistry(discover_entrypoints=False)
    loader = PluginLoader(registry=registry, project_root=examples_dir.parent.parent)

    p1 = examples_dir / "naming_convention.py"
    p2 = examples_dir / "max_dependencies.py"
    p3 = examples_dir / "module_ownership.py"

    loaded = loader.load_all([str(p1), str(p2), str(p3)])
    assert "naming_convention" in loaded
    assert "max_dependencies" in loaded
    assert "module_ownership" in loaded

    assert registry.is_registered("naming_convention")
    assert registry.is_registered("max_dependencies")
    assert registry.is_registered("module_ownership")

    m1 = registry.get_metadata("naming_convention")
    assert m1.required_fields == ("package_pattern", "allowed_suffixes")

    m2 = registry.get_metadata("max_dependencies")
    assert m2.required_fields == ("max_imports",)

    m3 = registry.get_metadata("module_ownership")
    assert m3.required_fields == ("ownership_map",)
