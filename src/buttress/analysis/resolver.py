"""Import resolution engine.

Resolves relative imports, symbol-level submodules, PEP 420 namespace packages,
standard library modules, and external third-party distributions.
"""

from __future__ import annotations

from typing import Optional

from buttress.analysis.external import ExternalDependencyResolver
from buttress.analysis.stdlib import is_stdlib_module
from buttress.domain.exceptions import InvalidRelativeImportError
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import Module, Project


class ImportResolver:
    """Resolves raw import statements against the project structure, stdlib, and third-party packages."""

    def __init__(
        self,
        project: Project,
        external_resolver: Optional[ExternalDependencyResolver] = None,
    ) -> None:
        self.project = project
        self.external_resolver = external_resolver or ExternalDependencyResolver()
        self._project_module_names: set[str] = set(project.modules.keys())

    def resolve(self, statement: ImportStatement) -> ImportStatement:
        """Resolve raw ImportStatement into a normalized, fully qualified ImportStatement."""
        source_mod = self.project.get_module(statement.source_module)
        is_source_package = source_mod.is_package if source_mod else False

        # 1. Handle relative imports
        if statement.is_relative or statement.target_module.startswith("."):
            return self._resolve_relative_import(statement, is_source_package)

        # 2. Handle absolute imports
        return self._resolve_absolute_import(statement)

    def _resolve_relative_import(
        self,
        statement: ImportStatement,
        is_source_package: bool,
    ) -> ImportStatement:
        raw_target = statement.target_module
        dots = 0
        while dots < len(raw_target) and raw_target[dots] == ".":
            dots += 1

        remainder = raw_target[dots:]
        source_parts = list(statement.source_module.split("."))

        # If source is a file (e.g. pkg.sub.mod), 1 dot means pkg.sub (parent)
        # If source is a package (pkg.sub.__init__), 1 dot means pkg.sub (itself)
        levels_to_pop = dots if not is_source_package else (dots - 1)

        if levels_to_pop > len(source_parts):
            raise InvalidRelativeImportError(
                import_string=statement.raw_statement or statement.target_module,
                source_file=str(statement.location.file_path),
                line=statement.location.line,
                package_depth=len(source_parts),
                attempted_depth=levels_to_pop,
            )

        base_parts = source_parts[: len(source_parts) - levels_to_pop] if levels_to_pop > 0 else source_parts
        if remainder:
            base_parts.extend(remainder.split("."))

        target_base = ".".join(base_parts)

        # Check if imported_symbol is actually a submodule!
        # e.g., 'from . import sibling_submod' -> target is pkg.sibling_submod
        target_module = target_base
        imported_sym = statement.imported_symbol

        if statement.imported_symbol:
            possible_submod = f"{target_base}.{statement.imported_symbol}"
            if possible_submod in self._project_module_names:
                target_module = possible_submod
                imported_sym = None

        return ImportStatement(
            source_module=statement.source_module,
            target_module=target_module,
            location=statement.location,
            kind=ImportKind.RELATIVE,
            imported_symbol=imported_sym,
            alias=statement.alias,
            is_type_checking=statement.is_type_checking,
            is_lazy=statement.is_lazy,
            is_dynamic=statement.is_dynamic,
            is_conditional=statement.is_conditional,
            raw_statement=statement.raw_statement,
        )

    def _resolve_absolute_import(self, statement: ImportStatement) -> ImportStatement:
        target = statement.target_module
        imported_sym = statement.imported_symbol

        # Check if imported_symbol is actually a project submodule
        # e.g. from myapp.domain import model -> where myapp.domain.model is a module
        if imported_sym:
            possible_submod = f"{target}.{imported_sym}"
            if possible_submod in self._project_module_names:
                target = possible_submod
                imported_sym = None

        return ImportStatement(
            source_module=statement.source_module,
            target_module=target,
            location=statement.location,
            kind=statement.kind,
            imported_symbol=imported_sym,
            alias=statement.alias,
            is_type_checking=statement.is_type_checking,
            is_lazy=statement.is_lazy,
            is_dynamic=statement.is_dynamic,
            is_conditional=statement.is_conditional,
            raw_statement=statement.raw_statement,
        )

    def is_project_module(self, module_name: str) -> bool:
        """Return True if module_name belongs to the current project."""
        if not module_name:
            return False
        if module_name in self._project_module_names:
            return True
        root = module_name.split(".")[0]
        if hasattr(self.project, "packages") and root in self.project.packages:
            return True
        for m in self._project_module_names:
            if m.startswith(module_name + ".") or module_name.startswith(m + "."):
                return True
        return False

    def is_stdlib(self, module_name: str) -> bool:
        """Return True if module belongs to Python standard library."""
        return is_stdlib_module(module_name)

    def is_external(self, module_name: str) -> bool:
        """Return True if module belongs to third-party distribution."""
        return self.external_resolver.is_installed_external(module_name)

