"""Regression tests for configured baseline path containment."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from click.testing import CliRunner

from buttress.api.project import Project
from buttress.application.baseline_service import BaselineService
from buttress.application.context import ApplicationContext
from buttress.cli.commands.baseline_cmd import baseline_create, baseline_update
from buttress.cli.commands.check_cmd import check_cmd
from buttress.configuration.models import ButtressConfig
from buttress.domain.exceptions import ConfigurationError
from buttress.server.server import ButtressServer


def _write_project(
    root: Path,
    config_format: str,
    *,
    baseline_file: str | None = None,
    baseline_path: str | None = None,
) -> None:
    package = root / "src" / "sample"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "core.py").write_text(
        "import sample.external\nclass Core: pass\n",
        encoding="utf-8",
    )
    (package / "external.py").write_text("class External: pass\n", encoding="utf-8")

    is_pyproject = config_format == "pyproject.toml"
    prefix = "[tool.buttress]\n" if is_pyproject else ""
    contract_table = "[[tool.buttress.contracts]]" if is_pyproject else "[[contracts]]"
    lines = [
        prefix.rstrip(),
        'source_roots = ["src"]',
        'project_packages = ["sample"]',
    ]
    if baseline_file is not None:
        lines.append(f"baseline_file = {json.dumps(baseline_file)}")
    lines.extend(
        [
            contract_table,
            'name = "No Direct External"',
            'type = "forbidden"',
            'source_modules = ["sample.core"]',
            'forbidden_modules = ["sample.external"]',
        ]
    )
    if baseline_path is not None:
        lines.extend(
            [
                "[tool.buttress.baseline]" if is_pyproject else "[baseline]",
                f"path = {json.dumps(baseline_path)}",
            ]
        )

    config_name = "pyproject.toml" if is_pyproject else "buttress.toml"
    (root / config_name).write_text(
        "\n".join(line for line in lines if line) + "\n",
        encoding="utf-8",
    )


def _invoke(command: Any, root: Path, args: list[str] | None = None) -> Any:
    return CliRunner().invoke(
        command,
        args or [],
        obj=ApplicationContext(project_root=root),
    )


def _http_json(
    url: str,
    method: str = "GET",
    body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    request = urllib.request.Request(
        url,
        data=(
            json.dumps(body).encode("utf-8")
            if body is not None
            else (b"" if method == "POST" else None)
        ),
        method=method,
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def _create_symlink(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target, target_is_directory=True)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"Directory symlink creation is unavailable: {exc}")


def test_get_baseline_path_default_relative_and_absolute_inside_project(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    canonical_root = root.resolve()

    assert ButtressConfig().get_baseline_path(root) == (canonical_root / "buttress.baseline.json")
    assert ButtressConfig(baseline_file="state/baseline.json").get_baseline_path(root) == (
        canonical_root / "state" / "baseline.json"
    )

    absolute_path = canonical_root / "absolute" / "baseline.json"
    assert ButtressConfig(baseline_file=str(absolute_path)).get_baseline_path(root) == absolute_path


@pytest.mark.parametrize(
    ("config_format", "setting"),
    [
        ("buttress.toml", "baseline_file"),
        ("buttress.toml", "baseline.path"),
        ("pyproject.toml", "baseline_file"),
        ("pyproject.toml", "baseline.path"),
    ],
)
def test_project_loads_custom_baseline_path_from_both_configuration_formats(
    tmp_path: Path,
    config_format: str,
    setting: str,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    if setting == "baseline_file":
        _write_project(root, config_format, baseline_file="state/custom.json")
    else:
        _write_project(root, config_format, baseline_path="state/custom.json")

    project = Project.open(root)

    assert project.baseline_path == (root.resolve() / "state" / "custom.json")


def test_project_baseline_path_uses_containment_for_legacy_config_objects(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    legacy_config = SimpleNamespace(
        baseline_file="../outside.json",
        baseline=None,
        plugins=[],
    )
    project = Project(root, legacy_config)

    with pytest.raises(ConfigurationError, match="outside the project root"):
        _ = project.baseline_path


@pytest.mark.parametrize(
    "config",
    [
        ButtressConfig(baseline_file=""),
        ButtressConfig(baseline_file="   "),
        ButtressConfig(baseline_file="\x00invalid.json"),
        ButtressConfig(baseline_file="."),
        ButtressConfig(baseline={"path": ""}),
        ButtressConfig(baseline={"path": None}),
    ],
    ids=[
        "empty-baseline-file",
        "whitespace-baseline-file",
        "null-byte",
        "project-root-directory",
        "empty-baseline-table-path",
        "non-string-baseline-table-path",
    ],
)
def test_get_baseline_path_rejects_invalid_or_empty_destinations(
    tmp_path: Path,
    config: ButtressConfig,
) -> None:
    root = tmp_path / "project"
    root.mkdir()

    with pytest.raises(ConfigurationError):
        config.get_baseline_path(root)


def test_get_baseline_path_rejects_traversal_and_external_absolute_path(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside.json"

    for config in (
        ButtressConfig(baseline_file="../outside.json"),
        ButtressConfig(baseline_file=str(outside)),
        ButtressConfig(baseline={"path": "../outside.json"}),
    ):
        with pytest.raises(ConfigurationError, match="outside the project root"):
            config.get_baseline_path(root)


def test_get_baseline_path_rejects_escaping_symlink_and_resolves_safe_symlink(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    _create_symlink(root / "outside-link", outside)

    with pytest.raises(ConfigurationError, match="outside the project root"):
        ButtressConfig(baseline_file="outside-link/baseline.json").get_baseline_path(root)

    inside = root / "inside"
    inside.mkdir()
    _create_symlink(root / "inside-link", inside)
    assert (
        ButtressConfig(baseline_file="inside-link/baseline.json").get_baseline_path(root)
        == inside / "baseline.json"
    )


@pytest.mark.parametrize("config_format", ["buttress.toml", "pyproject.toml"])
@pytest.mark.parametrize("setting", ["baseline_file", "baseline.path"])
@pytest.mark.parametrize("attack", ["traversal", "absolute", "symlink"])
def test_baseline_create_and_update_reject_unsafe_configured_paths(
    tmp_path: Path,
    config_format: str,
    setting: str,
    attack: str,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()

    if attack == "traversal":
        configured_path = "../outside/baseline.json"
    elif attack == "absolute":
        configured_path = str(outside / "baseline.json")
    else:
        _create_symlink(root / "outside-link", outside)
        configured_path = "outside-link/baseline.json"

    if setting == "baseline_file":
        _write_project(root, config_format, baseline_file=configured_path)
    else:
        _write_project(root, config_format, baseline_path=configured_path)

    sentinel = outside / "baseline.json"
    BaselineService().create_or_update_baseline([], sentinel)
    sentinel_content = sentinel.read_bytes()
    context = ApplicationContext(project_root=root)

    for command in (baseline_create, baseline_update):
        result = CliRunner().invoke(command, obj=context)
        assert isinstance(result.exception, ConfigurationError)
        assert sentinel.read_bytes() == sentinel_content


@pytest.mark.parametrize("config_format", ["buttress.toml", "pyproject.toml"])
def test_unsafe_baseline_path_is_rejected_by_sdk_check_and_web_api(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    config_format: str,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    _write_project(root, config_format, baseline_file="../outside.json")
    outside = tmp_path / "outside.json"
    BaselineService().create_or_update_baseline([], outside)
    sentinel = outside.read_bytes()

    load_calls = 0
    original_load = BaselineService.load_baseline

    def tracked_load(
        service: BaselineService,
        baseline_path: Path,
    ) -> Any:
        nonlocal load_calls
        load_calls += 1
        return original_load(service, baseline_path)

    monkeypatch.setattr(BaselineService, "load_baseline", tracked_load)
    project = Project.open(root)

    with pytest.raises(ConfigurationError):
        _ = project.baseline_path
    with pytest.raises(ConfigurationError):
        _ = project.baseline
    with pytest.raises(ConfigurationError):
        project.create_baseline()
    with pytest.raises(ConfigurationError):
        project.compare_baseline([])

    check_result = _invoke(check_cmd, root)
    assert isinstance(check_result.exception, ConfigurationError)

    server = ButtressServer(project, host="127.0.0.1", port=0)
    base_url = server.start_background()
    try:
        for method, route in (
            ("GET", "api/v1/baseline"),
            ("POST", "api/v1/baseline"),
            ("GET", "api/v1/baseline/diff"),
        ):
            status, body = _http_json(base_url + route, method)
            assert status == 400
            assert body["error"]["message"]
    finally:
        server.stop()

    assert load_calls == 0
    assert outside.read_bytes() == sentinel


@pytest.mark.parametrize("config_format", ["buttress.toml", "pyproject.toml"])
def test_valid_configured_baseline_cli_sdk_check_and_web_api_workflows(
    tmp_path: Path,
    config_format: str,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    _write_project(root, config_format, baseline_file="state/baseline.json")
    expected_path = root / "state" / "baseline.json"

    create_result = _invoke(baseline_create, root)
    assert create_result.exit_code == 0, create_result.output
    assert expected_path.is_file()
    update_result = _invoke(baseline_update, root)
    assert update_result.exit_code == 0, update_result.output

    check_result = _invoke(check_cmd, root)
    assert check_result.exit_code == 0, check_result.output
    no_baseline_result = _invoke(check_cmd, root, ["--no-baseline"])
    assert no_baseline_result.exit_code == 1

    project = Project.open(root)
    assert project.baseline is not None
    comparison = project.compare_baseline(project.check()[0])
    assert len(comparison.retained_findings) == 1
    project.create_baseline()

    server = ButtressServer(project, host="127.0.0.1", port=0)
    base_url = server.start_background()
    try:
        status, baseline = _http_json(base_url + "api/v1/baseline")
        assert status == 200
        assert baseline["exists"] is True
        assert baseline["count"] == 1

        status, diff = _http_json(base_url + "api/v1/baseline/diff")
        assert status == 200
        assert diff["has_drift"] is False
        assert diff["unchanged_violations_count"] == 1

        status, created = _http_json(base_url + "api/v1/baseline", "POST")
        assert status == 200
        assert created["status"] == "success"
        assert expected_path.is_file()

        status, checked = _http_json(base_url + "api/v1/check", "POST")
        assert status == 200
        assert checked["passed"] is False
        status, checked_with_baseline = _http_json(
            base_url + "api/v1/check",
            "POST",
            {"apply_baseline": True},
        )
        assert status == 200
        assert checked_with_baseline["baseline_applied"] is True
        assert checked_with_baseline["baselined_count"] == 1
        assert checked_with_baseline["active_count"] == 0
        assert checked_with_baseline["passed"] is True
    finally:
        server.stop()


def test_explicit_baseline_output_remains_independent_of_configured_path(
    tmp_path: Path,
) -> None:
    root = tmp_path / "project"
    root.mkdir()
    configured_sentinel = tmp_path / "configured-sentinel.json"
    configured_sentinel.write_text("unchanged", encoding="utf-8")
    _write_project(
        root,
        "buttress.toml",
        baseline_file="../configured-sentinel.json",
    )
    explicit_output = tmp_path / "explicit-output.json"

    result = _invoke(
        baseline_create,
        root,
        ["--output", str(explicit_output)],
    )

    assert result.exit_code == 0, result.output
    assert explicit_output.is_file()
    assert configured_sentinel.read_text(encoding="utf-8") == "unchanged"
