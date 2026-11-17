"""Regression tests for concurrent contract persistence and atomic file operations.

Verifies:
1. Multi-threaded simultaneous contract persistence without WinError 32 sharing violations.
2. Multi-process concurrent persistence with unique temporary file naming.
3. Preservation of existing valid configuration on serialization failure.
4. Temporary file cleanup on both success and failure paths.
5. In-memory state and disk state consistency.
6. Repeated writes and configuration reload semantic equivalence.
"""

from __future__ import annotations

import multiprocessing
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from buttress.api.project import Project
from buttress.configuration.loader import load_raw_toml
from buttress.utils.atomic_write import (
    atomic_write_bytes,
    atomic_write_json,
    atomic_write_toml,
)


def _process_worker(root_path_str: str, worker_id: int) -> tuple[int, str]:
    """Worker function for multi-process concurrency testing with zero lost updates."""
    import traceback
    root = Path(root_path_str)
    try:
        proj = Project.open(root=root)
        proj.add_or_update_contract({
            "name": f"contract_proc_{worker_id}",
            "type": "forbidden",
            "source_modules": [f"pkg.proc_{worker_id}"],
            "forbidden_modules": ["pkg.forbidden"],
        })
        return 0, ""
    except Exception:
        return 1, traceback.format_exc()


def _shared_process_worker(root_path_str: str, worker_id: int, is_shared: bool) -> tuple[int, str]:
    """Worker updating either a shared contract or an isolated contract."""
    import traceback
    root = Path(root_path_str)
    try:
        proj = Project.open(root=root)
        if is_shared:
            proj.add_or_update_contract({
                "name": "contract_shared",
                "type": "forbidden",
                "source_modules": ["pkg.shared"],
                "forbidden_modules": [f"pkg.forbidden_{worker_id}"],
                "description": f"Updated by worker {worker_id}",
            })
        else:
            proj.add_or_update_contract({
                "name": f"contract_isolated_{worker_id}",
                "type": "forbidden",
                "source_modules": [f"pkg.isolated_{worker_id}"],
                "forbidden_modules": ["pkg.forbidden"],
            })
        return 0, ""
    except Exception:
        return 1, traceback.format_exc()


def test_concurrent_threads_contract_persistence(tmp_path: Path):
    """Test 20 threads writing contracts simultaneously with all updates preserved."""
    cfg_file = tmp_path / "buttress.toml"
    cfg_file.write_text('packages = ["pkg"]\ncontracts = []\n', encoding="utf-8")

    proj = Project.open(root=tmp_path)
    errors: list[Exception] = []

    def thread_worker(i: int):
        try:
            proj.add_or_update_contract({
                "name": f"contract_thread_{i}",
                "type": "forbidden",
                "source_modules": [f"pkg.mod_{i}"],
                "forbidden_modules": ["pkg.forbidden"],
            })
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=thread_worker, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 0, f"Encountered thread persistence errors: {errors}"

    # Reload from disk and verify file is valid TOML and ALL 20 contracts survived
    persisted = load_raw_toml(cfg_file)
    assert "contracts" in persisted
    assert len(persisted["contracts"]) == 20
    persisted_names = {c["name"] for c in persisted["contracts"]}
    expected_names = {f"contract_thread_{i}" for i in range(20)}
    assert persisted_names == expected_names

    # Verify no dangling temporary files remain
    tmp_files = list(tmp_path.glob("*.tmp")) + list(tmp_path.glob(".*.tmp"))
    assert len(tmp_files) == 0


def test_concurrent_processes_contract_persistence(tmp_path: Path):
    """Test concurrent processes writing contracts simultaneously with zero lost updates."""
    cfg_file = tmp_path / "buttress.toml"
    cfg_file.write_text('packages = ["pkg"]\ncontracts = []\n', encoding="utf-8")

    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(processes=4) as pool:
        args = [(str(tmp_path), i) for i in range(8)]
        results = pool.starmap(_process_worker, args)

    failures = [err for code, err in results if code != 0]
    assert len(failures) == 0, f"Some process workers failed:\n" + "\n".join(failures)

    # Verify valid TOML persisted and ALL 8 contracts from all 8 processes survived
    persisted = load_raw_toml(cfg_file)
    assert "contracts" in persisted
    assert len(persisted["contracts"]) == 8
    persisted_names = {c["name"] for c in persisted["contracts"]}
    expected_names = {f"contract_proc_{i}" for i in range(8)}
    assert persisted_names == expected_names

    # Verify no dangling temporary files remain
    tmp_files = list(tmp_path.glob("*.tmp")) + list(tmp_path.glob(".*.tmp"))
    assert len(tmp_files) == 0


def test_concurrent_processes_identical_and_separate_contracts(tmp_path: Path):
    """Test simultaneous modifications to separate and identical contract collections."""
    cfg_file = tmp_path / "buttress.toml"
    cfg_file.write_text('packages = ["pkg"]\ncontracts = []\n', encoding="utf-8")

    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(processes=4) as pool:
        # 4 workers update identical 'contract_shared', 4 workers update isolated contracts
        args = [
            (str(tmp_path), i, (i % 2 == 0))
            for i in range(8)
        ]
        results = pool.starmap(_shared_process_worker, args)

    failures = [err for code, err in results if code != 0]
    assert len(failures) == 0, f"Process workers failed:\n" + "\n".join(failures)

    persisted = load_raw_toml(cfg_file)
    assert "contracts" in persisted
    persisted_names = {c["name"] for c in persisted["contracts"]}

    # All 4 odd-indexed workers created distinct contracts: isolated_1, isolated_3, isolated_5, isolated_7
    for i in (1, 3, 5, 7):
        assert f"contract_isolated_{i}" in persisted_names

    # The shared contract exists exactly once
    assert "contract_shared" in persisted_names
    shared_entries = [c for c in persisted["contracts"] if c["name"] == "contract_shared"]
    assert len(shared_entries) == 1
    # Total contracts is exactly 4 isolated + 1 shared = 5
    assert len(persisted["contracts"]) == 5


def test_failed_write_preserves_valid_configuration(tmp_path: Path):
    """Verify that a serialization failure does not destroy or overwrite existing valid configuration."""
    cfg_file = tmp_path / "buttress.toml"
    initial_content = 'packages = ["pkg"]\n\n[[contracts]]\nname = "original_safe_contract"\ntype = "forbidden"\nsource_modules = ["pkg.a"]\nforbidden_modules = ["pkg.b"]\n'
    cfg_file.write_text(initial_content, encoding="utf-8")

    proj = Project.open(root=tmp_path)
    initial_contracts = list(proj.contracts)
    assert len(initial_contracts) == 1
    assert initial_contracts[0]["name"] == "original_safe_contract"

    # Attempt to persist an un-serializable object (e.g. object with a lambda / non-primitive)
    class Unserializable:
        pass

    with pytest.raises(Exception):
        proj.save_contracts([{"name": "broken", "unserializable": Unserializable()}])

    # In-memory contracts must NOT diverge; must still equal initial contracts
    assert proj.contracts == initial_contracts

    # On-disk configuration must remain untouched and intact
    current_disk_content = cfg_file.read_text(encoding="utf-8")
    assert current_disk_content == initial_content

    # No dangling temporary files
    tmp_files = list(tmp_path.glob("*.tmp")) + list(tmp_path.glob(".*.tmp"))
    assert len(tmp_files) == 0


def test_repeated_writes_and_semantic_reload(tmp_path: Path):
    """Verify repeated sequential writes correctly update file and reload accurately."""
    cfg_file = tmp_path / "buttress.toml"
    cfg_file.write_text('packages = ["pkg"]\ncontracts = []\n', encoding="utf-8")

    proj = Project.open(root=tmp_path)

    for i in range(10):
        contracts = [
            {"name": f"seq_{j}", "type": "forbidden", "source_modules": [f"pkg.a_{j}"], "forbidden_modules": ["pkg.b"]}
            for j in range(i + 1)
        ]
        proj.save_contracts(contracts)
        assert len(proj.contracts) == i + 1

        # Re-open fresh project from disk and check semantic equivalence
        fresh_proj = Project.open(root=tmp_path)
        assert len(fresh_proj.contracts) == i + 1
        assert fresh_proj.contracts[-1]["name"] == f"seq_{i}"


def test_atomic_write_bytes_validation_error(tmp_path: Path):
    """Verify validate_func aborts before replacing target file if verification fails."""
    target = tmp_path / "data.txt"
    target.write_text("initial good data", encoding="utf-8")

    def failing_validator(data: bytes):
        raise ValueError("Payload corrupt")

    with pytest.raises(ValueError, match="Payload corrupt"):
        atomic_write_bytes(target, b"corrupted payload", validate_func=failing_validator)

    assert target.read_text(encoding="utf-8") == "initial good data"
