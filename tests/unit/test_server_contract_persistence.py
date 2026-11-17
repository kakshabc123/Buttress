"""Unit tests for server contract management and buttress.toml disk persistence."""

from __future__ import annotations

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore[no-redef]
import json
from pathlib import Path

import pytest

from buttress.api.project import Project
from buttress.server.api.handlers import register_api_routes
from buttress.server.router import Request, Router


@pytest.fixture
def temp_project(tmp_path: Path) -> Project:
    cfg_file = tmp_path / "buttress.toml"
    cfg_file.write_text("""
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "InitialContract"
type = "forbidden"
source_modules = ["app.presentation"]
forbidden_modules = ["app.data"]
severity = "error"
""")
    return Project.open(root=tmp_path, config=cfg_file)


class TestServerContractPersistence:
    """Validate that API contract endpoints mutate and atomically persist to buttress.toml."""

    def test_post_contract_persists_to_disk(self, temp_project: Project, tmp_path: Path) -> None:
        router = Router()
        register_api_routes(router, temp_project)

        req_body = {
            "name": "NewLayersContract",
            "type": "layers",
            "layers": ["presentation", "domain", "data"],
            "containers": ["app"],
            "closed": True,
            "severity": "error",
            "description": "Enforce strict layered architecture",
        }

        req_bytes = json.dumps(req_body).encode("utf-8")
        req = Request(
            method="POST",
            path="/api/v1/contracts",
            query_params={},
            headers={"Content-Type": "application/json"},
            body_bytes=req_bytes,
            path_params={},
        )
        res = router.dispatch(req)
        assert res.status_code == 201

        # Check in-memory configuration
        names = [c["name"] for c in temp_project.config.contracts]
        assert "NewLayersContract" in names

        # Check real on-disk TOML file
        cfg_file = tmp_path / "buttress.toml"
        assert cfg_file.is_file()
        on_disk_data = tomllib.loads(cfg_file.read_text(encoding="utf-8"))
        disk_contracts = on_disk_data.get("contracts", [])
        disk_names = [c["name"] for c in disk_contracts]
        assert "NewLayersContract" in disk_names

        saved_contract = next(c for c in disk_contracts if c["name"] == "NewLayersContract")
        assert saved_contract["layers"] == ["presentation", "domain", "data"]
        assert saved_contract["closed"] is True
        assert saved_contract["containers"] == ["app"]

    def test_delete_contract_persists_to_disk(self, temp_project: Project, tmp_path: Path) -> None:
        router = Router()
        register_api_routes(router, temp_project)

        req = Request(
            method="DELETE",
            path="/api/v1/contracts/InitialContract",
            query_params={},
            headers={},
            body_bytes=b"",
            path_params={},
        )
        res = router.dispatch(req)
        assert res.status_code == 200

        # Check in-memory
        names = [c["name"] for c in temp_project.config.contracts]
        assert "InitialContract" not in names

        # Check on-disk TOML file
        cfg_file = tmp_path / "buttress.toml"
        on_disk_data = tomllib.loads(cfg_file.read_text(encoding="utf-8"))
        disk_contracts = on_disk_data.get("contracts", [])
        disk_names = [c["name"] for c in disk_contracts]
        assert "InitialContract" not in disk_names
