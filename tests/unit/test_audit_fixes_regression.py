"""Regression tests for November 30, 2026 audit fixes (#3 strict parity and #7 plugin isolation)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from buttress.api.contracts import check_project
from buttress.api.project import Project
from buttress.cli.entrypoint import cli
from buttress.contracts.base import BaseContract, ContractResult
from buttress.contracts.registry import ContractRegistry
from buttress.domain.exceptions import PluginLoadError, UnresolvedModuleError
from buttress.domain.graph import DependencyGraph
from buttress.plugins.manager import PluginManager
from buttress.server.api.handlers import register_api_routes
from buttress.server.router import Request, Router


def _make_unresolved_project(root: Path, *, strict_toml: bool | None = None) -> Path:
    pkg = root / "pkg"
    pkg.mkdir(parents=True, exist_ok=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "app.py").write_text("import missing_internal_or_uninstalled_xyz\n", encoding="utf-8")

    lines = ['packages = ["pkg"]']
    if strict_toml is not None:
        lines.append(f"strict = {'true' if strict_toml else 'false'}")
    cfg_file = root / "buttress.toml"
    cfg_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return cfg_file


# ---------------------------------------------------------------------------
# Issue #3: Unified strict configuration parity across CLI, SDK, REST, & TOML
# ---------------------------------------------------------------------------


def test_strict_defaults_enabled_across_cli_and_sdk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Default ButtressConfig.strict=True must block unresolved non-conditional imports everywhere."""
    monkeypatch.delenv("BUTTRESS_STRICT", raising=False)
    cfg_file = _make_unresolved_project(tmp_path)

    project = Project.open(root=tmp_path, config=cfg_file)
    assert project.config.strict is True

    # Python SDK check_project & Project.check default to configured strict=True
    with pytest.raises(UnresolvedModuleError, match="missing_internal_or_uninstalled_xyz"):
        check_project(root=tmp_path, config=cfg_file)

    with pytest.raises(UnresolvedModuleError, match="missing_internal_or_uninstalled_xyz"):
        project.check()

    # CLI check defaults to strict exit code 4
    runner = CliRunner()
    res = runner.invoke(cli, ["--root", str(tmp_path), "--config", str(cfg_file), "check"])
    assert res.exit_code == 4
    assert "Analysis Incomplete" in res.output

    # REST POST /api/v1/check surfaces UnresolvedModuleError cleanly as 422
    router = Router()
    register_api_routes(router, project)
    resp = router.dispatch(Request("POST", "/api/v1/check", {}, {}, b"{}"))
    assert resp is not None
    assert resp.status_code == 422
    assert b"ANALYSIS_INCOMPLETE" in resp.body


def test_strict_toml_env_and_cli_overrides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify strict = false, BUTTRESS_STRICT, --no-strict-analysis, and --strict-analysis precedence."""
    cfg_file = _make_unresolved_project(tmp_path, strict_toml=False)
    monkeypatch.delenv("BUTTRESS_STRICT", raising=False)

    # 1. strict = false allows check to succeed cleanly across SDK and CLI
    res_sdk = check_project(root=tmp_path, config=cfg_file)
    assert res_sdk.passed is True

    runner = CliRunner()
    res_cli = runner.invoke(cli, ["--root", str(tmp_path), "--config", str(cfg_file), "check"])
    assert res_cli.exit_code == 0

    # 2. Explicit --strict-analysis overrides strict = false in TOML
    res_cli_strict = runner.invoke(
        cli,
        ["--root", str(tmp_path), "--config", str(cfg_file), "check", "--strict-analysis"],
    )
    assert res_cli_strict.exit_code == 4

    # 3. Explicit SDK strict=True overrides strict = false in TOML
    project = Project.open(root=tmp_path, config=cfg_file)
    with pytest.raises(UnresolvedModuleError):
        project.check(strict=True)

    # 4. BUTTRESS_STRICT=true enables strict mode when TOML sets strict=false,
    #    and --no-strict-analysis cleanly overrides both env & config.
    monkeypatch.setenv("BUTTRESS_STRICT", "true")
    project_env = Project.open(root=tmp_path, config=cfg_file)
    assert project_env.config.strict is True
    with pytest.raises(UnresolvedModuleError):
        project_env.check()

    res_no_strict = runner.invoke(
        cli,
        ["--root", str(tmp_path), "--config", str(cfg_file), "check", "--no-strict-analysis"],
    )
    assert res_no_strict.exit_code == 0


def test_strict_exempts_conditional_and_workspace_sibling_imports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Conditional try/except imports and sibling monorepo packages during --workspace runs do not trigger strict failures."""
    monkeypatch.delenv("BUTTRESS_STRICT", raising=False)

    # Conditional import project with strict = true
    cond_proj = tmp_path / "cond_proj"
    pkg = cond_proj / "pkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "app.py").write_text(
        "try:\n    import optional_missing_dep\nexcept ImportError:\n    optional_missing_dep = None\n",
        encoding="utf-8",
    )
    cfg = cond_proj / "buttress.toml"
    cfg.write_text('packages = ["pkg"]\nstrict = true\n', encoding="utf-8")

    runner = CliRunner()
    res = runner.invoke(cli, ["--root", str(cond_proj), "--config", str(cfg), "check"])
    assert res.exit_code == 0

    # Monorepo workspace slicing: pkg_a imports sibling pkg_b when running `--workspace pkg_a`
    mono = tmp_path / "mono"
    for name in ("pkg_a", "pkg_b"):
        pdir = mono / "packages" / name / "src" / name
        pdir.mkdir(parents=True)
        (pdir / "__init__.py").write_text("", encoding="utf-8")
    (mono / "packages" / "pkg_a" / "src" / "pkg_a" / "core.py").write_text("import pkg_b\n", encoding="utf-8")
    mono_cfg = mono / "buttress.toml"
    mono_cfg.write_text(
        """
strict = true
workspaces = [
  { name = "pkg_a", path = "packages/pkg_a", packages = ["pkg_a"], source_roots = ["src"] },
  { name = "pkg_b", path = "packages/pkg_b", packages = ["pkg_b"], source_roots = ["src"] },
]
""".lstrip(),
        encoding="utf-8",
    )

    res_ws = runner.invoke(
        cli,
        ["--root", str(mono), "--config", str(mono_cfg), "check", "--workspace", "pkg_a"],
    )
    assert res_ws.exit_code == 0


# ---------------------------------------------------------------------------
# Issue #7: Entry-point plugin diagnostics & broken-plugin isolation
# ---------------------------------------------------------------------------


class _HealthyPluginContract(BaseContract):
    contract_type = "healthy_ep_rule"

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        return self.create_result(passed=True)


class _AbstractPluginContract(BaseContract):
    pass


class _FakeEntryPoint:
    def __init__(self, name: str, loader: Any, value: str = "fake:Plugin") -> None:
        self.name = name
        self.value = value
        self.group = "buttress.contracts"
        self._loader = loader

    def load(self) -> Any:
        return self._loader()


def test_contract_registry_isolates_broken_entry_points_and_logs(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Broken entry points log diagnostics cleanly without blocking healthy subsequent plugins."""

    def _raise_import() -> Any:
        raise ImportError("missing optional runtime dependency")

    fake_eps = [
        _FakeEntryPoint("broken_import", _raise_import),
        _FakeEntryPoint("not_a_class", lambda: "definitely_not_a_class"),
        _FakeEntryPoint("abstract_plugin", lambda: _AbstractPluginContract),
        _FakeEntryPoint("healthy_ep", lambda: _HealthyPluginContract),
    ]

    monkeypatch.setattr("importlib.metadata.entry_points", lambda **kwargs: fake_eps)

    with caplog.at_level(logging.WARNING, logger="buttress.contracts.registry"):
        registry = ContractRegistry(discover_entrypoints=True)

    assert registry.is_registered("healthy_ep")
    assert registry.get_contract_class("healthy_ep") is _HealthyPluginContract

    errors = registry.entry_point_errors
    assert "broken_import" in errors
    assert "not_a_class" in errors
    assert "abstract_plugin" in errors
    assert "healthy_ep" not in errors
    assert any("broken_import" in rec.message for rec in caplog.records)


def test_plugin_manager_discovery_isolation_idempotency_and_strict_mode(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """PluginManager logs broken entry points, preserves healthy ones, stays idempotent, and supports strict=True."""

    def _boom() -> Any:
        raise RuntimeError("boom during load")

    fake_eps = [
        _FakeEntryPoint("bad_ep", _boom, value="bad_pkg:BadRule"),
        _FakeEntryPoint("good_ep", lambda: _HealthyPluginContract, value="good_pkg:GoodRule"),
    ]
    monkeypatch.setattr("importlib.metadata.entry_points", lambda **kwargs: fake_eps)

    with caplog.at_level(logging.WARNING):
        pm = PluginManager()
        loaded = pm.discover_entry_points()

    assert loaded == ["good_ep"]
    assert pm.registry.is_registered("good_ep")
    assert "bad_ep" in pm.discovery_errors
    assert "bad_ep" in pm.registry.entry_point_errors

    # strict=True raises PluginLoadError after isolating and recording failures
    with pytest.raises(PluginLoadError, match="bad_ep"):
        pm.discover_entry_points(strict=True)

    # Enumeration failure is recorded and logged instead of silently swallowed
    def _enum_fail(**kwargs: Any) -> Any:
        raise OSError("metadata store unreadable")

    monkeypatch.setattr("importlib.metadata.entry_points", _enum_fail)
    pm_err = PluginManager(registry=ContractRegistry(discover_entrypoints=False))
    assert pm_err.discover_entry_points() == []
    assert "__discovery__" in pm_err.discovery_errors
