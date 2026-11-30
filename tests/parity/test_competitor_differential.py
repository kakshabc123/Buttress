"""Real differential parity suite comparing Buttress against Import Linter and Tach."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


def _find_competitor_cmd(binary_name: str, package_name: str) -> list[str]:
    """Resolve an installed competitor CLI or fall back to uvx when available."""
    direct = shutil.which(binary_name)
    if direct:
        return [direct]
    uvx = shutil.which("uvx")
    if uvx:
        return [uvx, "--from", package_name, binary_name]
    pytest.skip(f"Neither '{binary_name}' nor 'uvx' is available in PATH.")
    return []


def _run_cmd(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Execute a CLI command in cwd with UTF-8 output capture and isolated PYTHONPATH."""
    env = os.environ.copy()
    src_dir = cwd / "src"
    py_path_entries = [str(src_dir) if src_dir.is_dir() else str(cwd)]
    if env.get("PYTHONPATH"):
        py_path_entries.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(py_path_entries)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


def _run_buttress(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run Buttress CLI against cwd using the active Python interpreter."""
    return _run_cmd([sys.executable, "-m", "buttress", *args], cwd=cwd)


def _write_files(root: Path, files: dict[str, str]) -> None:
    """Create fixture files under root."""
    for rel, content in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


class TestImportLinterDifferentialParity:
    """Differential checks comparing `buttress check` against real `lint-imports`."""

    def test_forbidden_contract_clean_violated_and_ignore_imports(self, tmp_path: Path) -> None:
        lint_imports = _find_competitor_cmd("lint-imports", "import-linter")
        _write_files(
            tmp_path,
            {
                "pyproject.toml": (
                    "[tool.importlinter]\n"
                    'root_package = "acme"\n\n'
                    "[[tool.importlinter.contracts]]\n"
                    'name = "No API to Data"\n'
                    'type = "forbidden"\n'
                    'source_modules = ["acme.api"]\n'
                    'forbidden_modules = ["acme.data"]\n'
                ),
                "buttress.toml": (
                    'source_roots = ["."]\n'
                    'project_packages = ["acme"]\n\n'
                    "[[contracts]]\n"
                    'name = "No API to Data"\n'
                    'type = "forbidden"\n'
                    'source_modules = ["acme.api"]\n'
                    'forbidden_modules = ["acme.data"]\n'
                    'severity = "error"\n'
                ),
                "acme/__init__.py": "",
                "acme/api/__init__.py": "from acme.service import run\n",
                "acme/service/__init__.py": "VALUE = 1\n",
                "acme/data/__init__.py": "SECRET = 42\n",
            },
        )

        # 1. Clean state: both pass with exit 0
        il_clean = _run_cmd(lint_imports, tmp_path)
        bt_clean = _run_buttress(tmp_path, "check", "-q")
        assert il_clean.returncode == 0, il_clean.stdout + il_clean.stderr
        assert bt_clean.returncode == 0, bt_clean.stdout + bt_clean.stderr

        # 2. Violated transitive chain: acme.api -> acme.service -> acme.data
        (tmp_path / "acme/service/__init__.py").write_text(
            "from acme.data import SECRET\nVALUE = SECRET\n",
            encoding="utf-8",
        )
        il_bad = _run_cmd(lint_imports, tmp_path)
        bt_bad = _run_buttress(tmp_path, "check", "-q")
        assert il_bad.returncode != 0
        assert bt_bad.returncode == 1
        assert "acme.api" in (il_bad.stdout + il_bad.stderr)
        assert "acme.api" in (bt_bad.stdout + bt_bad.stderr)

        # 3. Equivalent ignore_imports exemption: both pass again
        (tmp_path / "pyproject.toml").write_text(
            "[tool.importlinter]\n"
            'root_package = "acme"\n\n'
            "[[tool.importlinter.contracts]]\n"
            'name = "No API to Data"\n'
            'type = "forbidden"\n'
            'source_modules = ["acme.api"]\n'
            'forbidden_modules = ["acme.data"]\n'
            'ignore_imports = ["acme.service -> acme.data"]\n',
            encoding="utf-8",
        )
        (tmp_path / "buttress.toml").write_text(
            'source_roots = ["."]\n'
            'project_packages = ["acme"]\n\n'
            "[[contracts]]\n"
            'name = "No API to Data"\n'
            'type = "forbidden"\n'
            'source_modules = ["acme.api"]\n'
            'forbidden_modules = ["acme.data"]\n'
            'ignore_imports = ["acme.service -> acme.data"]\n'
            'severity = "error"\n',
            encoding="utf-8",
        )
        il_ignored = _run_cmd(lint_imports, tmp_path)
        bt_ignored = _run_buttress(tmp_path, "check", "-q")
        assert il_ignored.returncode == 0, il_ignored.stdout + il_ignored.stderr
        assert bt_ignored.returncode == 0, bt_ignored.stdout + bt_ignored.stderr

    def test_layers_and_independence_contracts_parity(self, tmp_path: Path) -> None:
        lint_imports = _find_competitor_cmd("lint-imports", "import-linter")
        _write_files(
            tmp_path,
            {
                "pyproject.toml": (
                    "[tool.importlinter]\n"
                    'root_package = "acme"\n\n'
                    "[[tool.importlinter.contracts]]\n"
                    'name = "Core Layers"\n'
                    'type = "layers"\n'
                    'layers = ["acme.web", "acme.domain", "acme.data"]\n\n'
                    "[[tool.importlinter.contracts]]\n"
                    'name = "Plugin Independence"\n'
                    'type = "independence"\n'
                    'modules = ["acme.p1", "acme.p2"]\n'
                ),
                "buttress.toml": (
                    'source_roots = ["."]\n'
                    'project_packages = ["acme"]\n\n'
                    "[[contracts]]\n"
                    'name = "Core Layers"\n'
                    'type = "layers"\n'
                    'layers = ["acme.web", "acme.domain", "acme.data"]\n'
                    'severity = "error"\n\n'
                    "[[contracts]]\n"
                    'name = "Plugin Independence"\n'
                    'type = "independence"\n'
                    'modules = ["acme.p1", "acme.p2"]\n'
                    'severity = "error"\n'
                ),
                "acme/__init__.py": "",
                "acme/web/__init__.py": "from acme.domain import handle\n",
                "acme/domain/__init__.py": "from acme.data import fetch\n\ndef handle():\n    return fetch()\n",
                "acme/data/__init__.py": "def fetch():\n    return 1\n",
                "acme/p1/__init__.py": "P1 = 1\n",
                "acme/p2/__init__.py": "P2 = 2\n",
            },
        )

        assert _run_cmd(lint_imports, tmp_path).returncode == 0
        assert _run_buttress(tmp_path, "check", "-q").returncode == 0

        # Break both layers (data -> web) and independence (p1 -> p2)
        (tmp_path / "acme/data/__init__.py").write_text(
            "from acme.web import *\n\ndef fetch():\n    return 1\n",
            encoding="utf-8",
        )
        (tmp_path / "acme/p1/__init__.py").write_text(
            "from acme.p2 import P2\nP1 = P2\n",
            encoding="utf-8",
        )
        il_bad = _run_cmd(lint_imports, tmp_path)
        bt_bad = _run_buttress(tmp_path, "check", "-q")
        assert il_bad.returncode != 0
        assert bt_bad.returncode == 1


class TestTachDifferentialParity:
    """Differential checks comparing `buttress check` against real `tach check`."""

    def test_module_policies_utility_and_circular_dependencies(self, tmp_path: Path) -> None:
        tach = _find_competitor_cmd("tach", "tach")
        _write_files(
            tmp_path,
            {
                "tach.toml": (
                    'source_roots = ["src"]\n'
                    "forbid_circular_dependencies = true\n\n"
                    "[[modules]]\n"
                    'path = "app.api"\n'
                    'depends_on = ["app.service"]\n\n'
                    "[[modules]]\n"
                    'path = "app.service"\n'
                    "depends_on = []\n\n"
                    "[[modules]]\n"
                    'path = "app.db"\n'
                    "depends_on = []\n\n"
                    "[[modules]]\n"
                    'path = "app.utils"\n'
                    "depends_on = []\n"
                    "utility = true\n"
                ),
                "buttress.toml": (
                    'source_roots = ["src"]\n'
                    'project_packages = ["app"]\n\n'
                    "[[modules]]\n"
                    'path = "app.api"\n'
                    'depends_on = ["app.service"]\n\n'
                    "[[modules]]\n"
                    'path = "app.service"\n'
                    "depends_on = []\n\n"
                    "[[modules]]\n"
                    'path = "app.db"\n'
                    "depends_on = []\n\n"
                    "[[modules]]\n"
                    'path = "app.utils"\n'
                    "depends_on = []\n"
                    "is_utility = true\n\n"
                    "[[contracts]]\n"
                    'name = "AcyclicApp"\n'
                    'type = "acyclic_siblings"\n'
                    'parent_package = "app"\n'
                    'severity = "error"\n'
                ),
                "src/app/__init__.py": "",
                "src/app/api/__init__.py": (
                    "from app.service import run\n"
                    "from app.utils import helper\n"
                ),
                "src/app/service/__init__.py": "def run():\n    return 1\n",
                "src/app/db/__init__.py": "DB = True\n",
                "src/app/utils/__init__.py": "def helper():\n    return 2\n",
            },
        )

        # 1. Clean + utility exemption: both pass
        tc_clean = _run_cmd([*tach, "check"], tmp_path)
        bt_clean = _run_buttress(tmp_path, "check", "-q")
        assert tc_clean.returncode == 0, tc_clean.stdout + tc_clean.stderr
        assert bt_clean.returncode == 0, bt_clean.stdout + bt_clean.stderr

        # 2. Undeclared dependency (app.api -> app.db): both fail
        (tmp_path / "src/app/api/__init__.py").write_text(
            "from app.service import run\nfrom app.db import DB\n",
            encoding="utf-8",
        )
        tc_undecl = _run_cmd([*tach, "check"], tmp_path)
        bt_undecl = _run_buttress(tmp_path, "check", "-q")
        assert tc_undecl.returncode != 0
        assert bt_undecl.returncode == 1

        # 3. Documented intentional inline-ignore syntax difference:
        #    Tach honors `# tach-ignore`, Buttress honors `# buttress: ignore`
        (tmp_path / "src/app/api/__init__.py").write_text(
            "from app.service import run\n"
            "# tach-ignore\n"
            "from app.db import DB  # buttress: ignore\n",
            encoding="utf-8",
        )
        tc_ignored = _run_cmd([*tach, "check"], tmp_path)
        bt_ignored = _run_buttress(tmp_path, "check", "-q")
        assert tc_ignored.returncode == 0, tc_ignored.stdout + tc_ignored.stderr
        assert bt_ignored.returncode == 0, bt_ignored.stdout + bt_ignored.stderr

        # 4. Circular dependency (app.service <-> app.db): both fail
        (tmp_path / "src/app/api/__init__.py").write_text("from app.service import run\n", encoding="utf-8")
        (tmp_path / "src/app/service/__init__.py").write_text("from app.db import DB\n", encoding="utf-8")
        (tmp_path / "src/app/db/__init__.py").write_text("from app.service import run\n", encoding="utf-8")
        tc_cycle = _run_cmd([*tach, "check"], tmp_path)
        bt_cycle = _run_buttress(tmp_path, "check", "-q")
        assert tc_cycle.returncode != 0
        assert bt_cycle.returncode == 1

    def test_public_interfaces_and_visibility_parity(self, tmp_path: Path) -> None:
        tach = _find_competitor_cmd("tach", "tach")
        _write_files(
            tmp_path,
            {
                "tach.toml": (
                    'source_roots = ["src"]\n\n'
                    "[[modules]]\n"
                    'path = "app.api"\n'
                    'depends_on = ["app.billing"]\n\n'
                    "[[modules]]\n"
                    'path = "app.other"\n'
                    "depends_on = []\n\n"
                    "[[modules]]\n"
                    'path = "app.billing"\n'
                    "depends_on = []\n"
                    'visibility = ["app.api"]\n\n'
                    "[[interfaces]]\n"
                    'expose = ["charge"]\n'
                    'from = ["app.billing"]\n'
                ),
                "buttress.toml": (
                    'source_roots = ["src"]\n'
                    'project_packages = ["app"]\n\n'
                    "[[modules]]\n"
                    'path = "app.api"\n'
                    'depends_on = ["app.billing"]\n\n'
                    "[[modules]]\n"
                    'path = "app.other"\n'
                    "depends_on = []\n\n"
                    "[[modules]]\n"
                    'path = "app.billing"\n'
                    "depends_on = []\n"
                    'visibility = ["app.api"]\n'
                    'public_interface = ["charge"]\n'
                ),
                "src/app/__init__.py": "",
                "src/app/api/__init__.py": "from app.billing import charge\n",
                "src/app/other/__init__.py": "VALUE = 1\n",
                "src/app/billing/__init__.py": "def charge():\n    return 10\n\ndef _internal():\n    return 0\n",
            },
        )

        # 1. Permitted caller importing exposed symbol: both pass
        assert _run_cmd([*tach, "check"], tmp_path).returncode == 0
        assert _run_buttress(tmp_path, "check", "-q").returncode == 0

        # 2. Unexposed private symbol: both fail
        (tmp_path / "src/app/api/__init__.py").write_text(
            "from app.billing import _internal\n",
            encoding="utf-8",
        )
        assert _run_cmd([*tach, "check"], tmp_path).returncode != 0
        assert _run_buttress(tmp_path, "check", "-q").returncode == 1

        # 3. Unpermitted caller (app.other -> app.billing.charge): both fail
        (tmp_path / "src/app/api/__init__.py").write_text("from app.billing import charge\n", encoding="utf-8")
        (tmp_path / "src/app/other/__init__.py").write_text("from app.billing import charge\n", encoding="utf-8")
        assert _run_cmd([*tach, "check"], tmp_path).returncode != 0
        assert _run_buttress(tmp_path, "check", "-q").returncode == 1
