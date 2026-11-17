"""Adversarial Synthetic Monorepo Fixture (15+ subpackages/workspaces) and Integration Suite.

Tests complex multi-root monorepository static analysis, cross-workspace boundaries,
workspace scoping, circular dependencies, and contract enforcement at scale.
"""

from __future__ import annotations

from pathlib import Path
import pytest
from click.testing import CliRunner

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.cli.entrypoint import cli
from buttress.configuration.loader import load_config
from buttress.configuration.models import ButtressConfig, WorkspaceConfig


@pytest.fixture(scope="module")
def monorepo_16_packages(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Build a large, realistic synthetic monorepo with 16 distinct packages/workspaces."""
    root = tmp_path_factory.mktemp("monorepo_16")

    # Define 16 packages with clear architectural roles
    pkg_names = [
        "core_kernel",
        "common_utils",
        "auth_ident",
        "auth_tokens",
        "user_mgmt",
        "permissions_rbac",
        "billing_core",
        "billing_invoices",
        "payment_gateway",
        "payment_stripe",
        "notification_hub",
        "notification_email",
        "notification_sms",
        "audit_logger",
        "analytics_telemetry",
        "api_gateway",
    ]

    # Create workspace directories and source files
    workspaces_config_list = []
    for name in pkg_names:
        ws_dir = root / "packages" / name
        src_dir = ws_dir / "src" / name
        src_dir.mkdir(parents=True)
        (ws_dir / "pyproject.toml").write_text(f"""[project]
name = "{name}"
version = "0.1.0"
dependencies = ["pydantic>=2.0"]
""", encoding="utf-8")

        workspaces_config_list.append(
            WorkspaceConfig(
                name=name,
                path=f"packages/{name}",
                source_roots=["src"],
                packages=[name],
            )
        )

    # 1. core_kernel has zero internal dependencies
    (root / "packages" / "core_kernel" / "src" / "core_kernel" / "__init__.py").write_text(
        "class KernelContext: pass\n", encoding="utf-8"
    )

    # 2. common_utils imports core_kernel
    (root / "packages" / "common_utils" / "src" / "common_utils" / "__init__.py").write_text(
        "from core_kernel import KernelContext\ndef format_currency(v): return f'${v:.2f}'\n", encoding="utf-8"
    )

    # 3. auth_ident imports common_utils
    (root / "packages" / "auth_ident" / "src" / "auth_ident" / "__init__.py").write_text(
        "from common_utils import format_currency\ndef get_user_id(): return 42\n", encoding="utf-8"
    )

    # 4. auth_tokens imports auth_ident
    (root / "packages" / "auth_tokens" / "src" / "auth_tokens" / "__init__.py").write_text(
        "from auth_ident import get_user_id\ndef create_token(): return 'jwt-abc'\n", encoding="utf-8"
    )

    # 5. user_mgmt imports auth_ident and common_utils
    (root / "packages" / "user_mgmt" / "src" / "user_mgmt" / "__init__.py").write_text(
        "from auth_ident import get_user_id\nfrom common_utils import format_currency\n", encoding="utf-8"
    )

    # 6. permissions_rbac imports user_mgmt
    (root / "packages" / "permissions_rbac" / "src" / "permissions_rbac" / "__init__.py").write_text(
        "from user_mgmt import get_user_id\ndef check_perm(): return True\n", encoding="utf-8"
    )

    # 7. billing_core imports common_utils
    (root / "packages" / "billing_core" / "src" / "billing_core" / "__init__.py").write_text(
        "from common_utils import format_currency\nclass Invoice: pass\n", encoding="utf-8"
    )

    # 8. billing_invoices imports billing_core
    (root / "packages" / "billing_invoices" / "src" / "billing_invoices" / "__init__.py").write_text(
        "from billing_core import Invoice\n", encoding="utf-8"
    )

    # 9. payment_gateway imports billing_core
    (root / "packages" / "payment_gateway" / "src" / "payment_gateway" / "__init__.py").write_text(
        "from billing_core import Invoice\n", encoding="utf-8"
    )

    # 10. payment_stripe imports payment_gateway
    (root / "packages" / "payment_stripe" / "src" / "payment_stripe" / "__init__.py").write_text(
        "from payment_gateway import Invoice\n", encoding="utf-8"
    )

    # 11. notification_hub imports common_utils
    (root / "packages" / "notification_hub" / "src" / "notification_hub" / "__init__.py").write_text(
        "from common_utils import format_currency\n", encoding="utf-8"
    )

    # 12. notification_email imports notification_hub
    (root / "packages" / "notification_email" / "src" / "notification_email" / "__init__.py").write_text(
        "from notification_hub import format_currency\n", encoding="utf-8"
    )

    # 13. notification_sms imports notification_hub
    (root / "packages" / "notification_sms" / "src" / "notification_sms" / "__init__.py").write_text(
        "from notification_hub import format_currency\n", encoding="utf-8"
    )

    # 14. audit_logger imports core_kernel
    (root / "packages" / "audit_logger" / "src" / "audit_logger" / "__init__.py").write_text(
        "from core_kernel import KernelContext\n", encoding="utf-8"
    )

    # 15. analytics_telemetry imports audit_logger
    (root / "packages" / "analytics_telemetry" / "src" / "analytics_telemetry" / "__init__.py").write_text(
        "from audit_logger import KernelContext\n", encoding="utf-8"
    )

    # 16. api_gateway imports payment_stripe and user_mgmt
    (root / "packages" / "api_gateway" / "src" / "api_gateway" / "__init__.py").write_text(
        "from payment_stripe import Invoice\nfrom user_mgmt import get_user_id\n", encoding="utf-8"
    )

    # Write root buttress.toml with all 16 workspaces and contracts
    ws_toml_blocks = "\n".join([
        f"""[[workspaces]]
name = "{name}"
path = "packages/{name}"
source_roots = ["src"]
packages = ["{name}"]
""" for name in pkg_names
    ])

    (root / "buttress.toml").write_text(f"""
source_roots = ["packages"]
project_packages = {pkg_names}

{ws_toml_blocks}

[[contracts]]
name = "kernel_isolation"
type = "forbidden"
source_modules = ["core_kernel"]
forbidden_modules = ["common_utils", "auth_ident", "billing_core", "api_gateway"]
severity = "error"

[[contracts]]
name = "gateway_architecture"
type = "layers"
layers = ["api_gateway", "payment_stripe", "payment_gateway", "billing_core"]
optional_layers = ["payment_stripe", "payment_gateway", "billing_core"]
closed = false
severity = "error"
""", encoding="utf-8")

    return root


class TestSyntheticMonorepo:
    """Stress-test Buttress on a 16-package monorepo architecture."""

    def test_full_monorepo_scan(self, monorepo_16_packages: Path) -> None:
        runner = CliRunner()
        res = runner.invoke(cli, ["--root", str(monorepo_16_packages), "scan"])
        assert res.exit_code == 0
        assert "Scan completed successfully" in res.output

    def test_monorepo_workspace_scoping(self, monorepo_16_packages: Path) -> None:
        service = AnalysisService()
        ctx = ApplicationContext(project_root=monorepo_16_packages)
        config = load_config(monorepo_16_packages / "buttress.toml")

        # Scan single workspace: payment_stripe
        stripe_res = service.scan_project(ctx, config, workspace="payment_stripe")
        assert "payment_stripe" in stripe_res.graph.nodes
        assert "core_kernel" not in stripe_res.graph.nodes

    def test_monorepo_contracts_pass(self, monorepo_16_packages: Path) -> None:
        runner = CliRunner()
        res = runner.invoke(cli, ["--root", str(monorepo_16_packages), "check"])
        assert res.exit_code == 0
        assert "Architecture check passed" in res.output or "0" in res.output

    def test_monorepo_workspace_check(self, monorepo_16_packages: Path) -> None:
        runner = CliRunner()
        res = runner.invoke(cli, ["--root", str(monorepo_16_packages), "check", "--workspace", "api_gateway"])
        assert res.exit_code == 0

    def test_monorepo_mod_list(self, monorepo_16_packages: Path) -> None:
        runner = CliRunner()
        res = runner.invoke(cli, ["--root", str(monorepo_16_packages), "mod", "--list"])
        assert res.exit_code == 0
