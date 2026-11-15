"""Tests enforcing Buttress's internal architectural boundaries and invariants.

Validates that Domain Layer components remain pure and decoupled from
outer infrastructure or interface dependencies.
"""

import ast
from pathlib import Path

from buttress.domain.exceptions import ButtressError
from buttress.version import __version__


class TestInternalArchitectureBoundaries:
    def test_domain_layer_has_no_outer_dependencies(self) -> None:
        """Domain layer must NOT import from click, rich, grimp, libcst, or pytest."""
        domain_dir = Path("src/buttress/domain")
        forbidden_imports = {"click", "rich", "grimp", "libcst", "pytest"}

        for py_file in domain_dir.glob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root_pkg = alias.name.split(".")[0]
                        assert root_pkg not in forbidden_imports, (
                            f"Domain file '{py_file.name}' illegally imports '{alias.name}'"
                        )
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        root_pkg = node.module.split(".")[0]
                        assert root_pkg not in forbidden_imports, (
                            f"Domain file '{py_file.name}' illegally imports from '{node.module}'"
                        )

    def test_all_exceptions_inherit_from_buttress_error(self) -> None:
        """All domain and application exceptions must subclass ButtressError."""
        import buttress.domain.exceptions as exc_mod

        for attr_name in dir(exc_mod):
            attr = getattr(exc_mod, attr_name)
            if isinstance(attr, type) and issubclass(attr, Exception) and attr is not Exception:
                assert issubclass(attr, ButtressError), (
                    f"Exception '{attr_name}' must inherit from ButtressError"
                )

    def test_version_string_format(self) -> None:
        """Version string must be semantic and non-empty."""
        assert __version__
        parts = __version__.split(".")
        assert len(parts) >= 3

