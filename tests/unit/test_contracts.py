"""Unit tests for Import Linter and Tach architectural contracts."""

from pathlib import Path

import pytest

from buttress.contracts.acyclic_siblings import AcyclicSiblingsContract
from buttress.contracts.forbidden import ForbiddenContract
from buttress.contracts.independence import IndependenceContract
from buttress.contracts.layers import LayersContract
from buttress.contracts.module_policy import ModulePolicyContract
from buttress.contracts.protected import ProtectedContract
from buttress.contracts.public_interface import PublicInterfaceContract
from buttress.contracts.registry import ContractRegistry
from buttress.domain.exceptions import UnknownContractTypeError
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation
from buttress.domain.policy import ModulePolicy


class TestForbiddenContract:
    def test_forbidden_direct_and_indirect(self, simple_graph: DependencyGraph) -> None:
        # simple_graph has: interfaces -> services -> domain -> infrastructure
        contract = ForbiddenContract(
            name="NoDirectInfraInInterfaces",
            source_modules=["myapp.interfaces"],
            forbidden_modules=["myapp.infrastructure"],
            allow_indirect=False,
        )
        res = contract.evaluate(simple_graph)
        assert not res.passed
        assert len(res.findings) == 1
        assert "Forbidden import chain" in res.findings[0].message
        assert res.findings[0].import_chain == (
            "myapp.interfaces",
            "myapp.services",
            "myapp.domain",
            "myapp.infrastructure",
        )

    def test_forbidden_allow_indirect_passes(self, simple_graph: DependencyGraph) -> None:
        contract = ForbiddenContract(
            name="OnlyDirectForbidden",
            source_modules=["myapp.interfaces"],
            forbidden_modules=["myapp.infrastructure"],
            allow_indirect=True,
        )
        res = contract.evaluate(simple_graph)
        # interfaces does not directly import infrastructure
        assert res.passed

    def test_forbidden_with_ignore_rule(self, simple_graph: DependencyGraph) -> None:
        contract = ForbiddenContract(
            name="IgnoredForbidden",
            source_modules=["myapp.interfaces"],
            forbidden_modules=["myapp.infrastructure"],
            ignore_imports=["myapp.services -> myapp.domain"],
        )
        res = contract.evaluate(simple_graph)
        assert res.passed


class TestProtectedContract:
    def test_protected_package_enforcement(self) -> None:
        loc = SourceLocation(Path("src.py"), 1, 0)
        stmts = [
            # internal import inside protected package
            ImportStatement(
                source_module="myapp.protected_pkg.sub",
                target_module="myapp.protected_pkg",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
            # authorized importer
            ImportStatement(
                source_module="myapp.authorized",
                target_module="myapp.protected_pkg",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
            # unauthorized importer
            ImportStatement(
                source_module="myapp.intruder",
                target_module="myapp.protected_pkg",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
        ]
        graph = DependencyGraph.from_import_statements(stmts)

        contract = ProtectedContract(
            name="ProtectCore",
            packages=["myapp.protected_pkg"],
            allowed_importers=["myapp.authorized"],
        )
        res = contract.evaluate(graph)
        assert not res.passed
        assert len(res.findings) == 1
        assert "myapp.intruder" in res.findings[0].message


class TestLayersContract:
    def test_layers_downward_passes(self, simple_graph: DependencyGraph) -> None:
        # interfaces (0) -> services (1) -> domain (2) -> infrastructure (3)
        contract = LayersContract(
            name="LayerTest",
            layers=["myapp.interfaces", "myapp.services", "myapp.domain", "myapp.infrastructure"],
        )
        res = contract.evaluate(simple_graph)
        assert res.passed

    def test_layers_upward_breach_fails(self) -> None:
        loc = SourceLocation(Path("src.py"), 1, 0)
        # domain (lower) imports api (higher)
        stmt = ImportStatement(
            source_module="myapp.domain",
            target_module="myapp.api",
            location=loc,
            kind=ImportKind.DIRECT,
        )
        graph = DependencyGraph.from_import_statements([stmt])

        contract = LayersContract(
            name="LayerUpwardBreach",
            layers=["myapp.api", "myapp.domain"],
        )
        res = contract.evaluate(graph)
        assert not res.passed
        assert "illegally imports from higher layer" in res.findings[0].message

    def test_layers_exhaustive_validation(self) -> None:
        loc = SourceLocation(Path("src.py"), 1, 0)
        stmts = [
            ImportStatement(
                source_module="myapp.api",
                target_module="myapp.domain",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
            # Unassigned submodule in container
            ImportStatement(
                source_module="myapp.rogue",
                target_module="myapp.domain",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
        ]
        graph = DependencyGraph.from_import_statements(stmts)

        contract = LayersContract(
            name="ExhaustiveLayers",
            containers=["myapp"],
            layers=["api", "domain"],
            exhaustive=True,
        )
        res = contract.evaluate(graph)
        assert not res.passed
        exhaustive_findings = [f for f in res.findings if "Exhaustive layer breach" in f.message]
        assert len(exhaustive_findings) == 1
        assert "myapp.rogue" in exhaustive_findings[0].message


class TestIndependenceContract:
    def test_independence_violation(self) -> None:
        loc = SourceLocation(Path("src.py"), 1, 0)
        stmt = ImportStatement(
            source_module="pkg.module_a",
            target_module="pkg.module_b",
            location=loc,
            kind=ImportKind.DIRECT,
        )
        graph = DependencyGraph.from_import_statements([stmt])

        contract = IndependenceContract(
            name="MutuallyIndependent",
            modules=["pkg.module_a", "pkg.module_b", "pkg.module_c"],
        )
        res = contract.evaluate(graph)
        assert not res.passed
        assert "Independence breach" in res.findings[0].message


class TestAcyclicSiblingsContract:
    def test_acyclic_siblings_cycle_detected(self) -> None:
        loc = SourceLocation(Path("src.py"), 1, 0)
        stmts = [
            ImportStatement(
                source_module="myapp.features.billing.models",
                target_module="myapp.features.users.service",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
            ImportStatement(
                source_module="myapp.features.users.auth",
                target_module="myapp.features.billing.helpers",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
        ]
        graph = DependencyGraph.from_import_statements(stmts)

        contract = AcyclicSiblingsContract(
            name="NoCycleBetweenFeatures",
            parent_package="myapp.features",
        )
        res = contract.evaluate(graph)
        assert not res.passed
        assert "Circular dependency between sibling packages" in res.findings[0].message


class TestModulePolicyContract:
    def test_module_policy_depends_on_and_cannot_depend(self) -> None:
        loc = SourceLocation(Path("src.py"), 1, 0)
        stmts = [
            ImportStatement(
                source_module="myapp.domain.model",
                target_module="myapp.utils.helpers",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
            ImportStatement(
                source_module="myapp.domain.model",
                target_module="myapp.infrastructure.db",
                location=loc,
                kind=ImportKind.DIRECT,
            ),
        ]
        graph = DependencyGraph.from_import_statements(stmts)

        policy = ModulePolicy(
            path="myapp.domain",
            depends_on=("myapp.utils",),
            cannot_depend_on=("myapp.infrastructure",),
        )
        contract = ModulePolicyContract(
            name="DomainPolicy",
            policies=[policy],
        )
        res = contract.evaluate(graph)
        assert not res.passed
        # Should flag cannot_depend_on for infrastructure
        assert any("cannot_depend_on" in f.message for f in res.findings)


class TestPublicInterfaceContract:
    def test_public_interface_enforcement(self) -> None:
        loc = SourceLocation(Path("src/caller.py"), 10, 0)

        # Mock direct import
        stmt_good = ImportStatement(
            source_module="myapp.caller",
            target_module="myapp.api",
            imported_symbol="PublicService",
            location=loc,
            kind=ImportKind.FROM,
        )
        stmt_bad = ImportStatement(
            source_module="myapp.caller",
            target_module="myapp.api",
            imported_symbol="internal_secret_func",
            location=loc,
            kind=ImportKind.FROM,
        )
        graph = DependencyGraph.from_import_statements([stmt_good, stmt_bad])

        contract = PublicInterfaceContract(
            name="ApiPublicInterface",
            module_path="myapp.api",
            public_interface=["PublicService"],
        )
        res = contract.evaluate(graph)
        assert not res.passed
        assert len(res.findings) == 1
        assert "internal_secret_func" in res.findings[0].message

    def test_exclusive_public_interface_rejects_direct_submodule_imports(self) -> None:
        """exclusive=True rejects symbol-less import pkg.internal while allowing listed public symbols."""
        loc = SourceLocation(Path("src/caller.py"), 5, 0)
        stmts = [
            # Allowed: public symbol imported from submodule or package facade
            ImportStatement(
                source_module="myapp.caller",
                target_module="myapp.api.internal",
                imported_symbol="PublicService",
                location=loc,
                kind=ImportKind.FROM,
            ),
            # Disallowed under exclusive=True: symbol-less direct submodule import
            ImportStatement(
                source_module="myapp.caller",
                target_module="myapp.api.helpers",
                location=SourceLocation(Path("src/caller.py"), 7, 0),
                kind=ImportKind.DIRECT,
            ),
        ]
        graph = DependencyGraph.from_import_statements(stmts)

        excl_contract = PublicInterfaceContract(
            name="ApiExclusiveInterface",
            module_path="myapp.api",
            public_interface=["PublicService"],
            exclusive=True,
        )
        res_excl = excl_contract.evaluate(graph)
        assert not res_excl.passed
        assert len(res_excl.findings) == 1
        assert res_excl.findings[0].id == "exclusive_interface_breach_myapp.caller_myapp.api.helpers"
        assert "Import from 'myapp.api'" in (res_excl.findings[0].guidance or "")

        non_excl_contract = PublicInterfaceContract(
            name="ApiNonExclusiveInterface",
            module_path="myapp.api",
            public_interface=["PublicService"],
            exclusive=False,
        )
        res_non_excl = non_excl_contract.evaluate(graph)
        assert res_non_excl.passed
        assert len(res_non_excl.findings) == 0


class TestContractRegistry:
    def test_registry_factory(self) -> None:
        registry = ContractRegistry()
        contract = registry.create_contract(
            {
                "name": "MyRule",
                "type": "forbidden",
                "source_modules": ["a"],
                "forbidden_modules": ["b"],
            }
        )
        assert isinstance(contract, ForbiddenContract)
        assert contract.name == "MyRule"

    def test_registry_create_module_policy(self) -> None:
        registry = ContractRegistry()
        contract = registry.create_contract(
            {
                "name": "MyModulePolicy",
                "type": "module_policy",
                "policies": [
                    {
                        "path": "app.services",
                        "depends_on": ["app.domain"],
                        "cannot_depend_on": ["app.db"],
                    }
                ],
            }
        )
        assert isinstance(contract, ModulePolicyContract)
        assert contract.name == "MyModulePolicy"
        assert len(contract.policies) == 1
        assert contract.policies[0].path == "app.services"
        assert contract.policies[0].depends_on == ("app.domain",)
        assert contract.policies[0].cannot_depend_on == ("app.db",)

    def test_registry_unknown_type_raises_error(self) -> None:
        registry = ContractRegistry()
        with pytest.raises(UnknownContractTypeError):
            registry.create_contract({"name": "Bad", "type": "alien_contract"})


