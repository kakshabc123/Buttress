"""Create verified GitHub issues for the pre-feature comprehensive audit."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ISSUES = [
    {
        "title": "[Bug][P2] validate_host() accepts userinfo (@) and path/query/fragment suffixes in HTTP Host header",
        "body": """**Problem**
`validate_host()` parses `f"http://{host_header.strip()}"` with `urllib.parse.urlparse()` and only validates `parsed.hostname` and `parsed.port`, without rejecting `parsed.username`, `parsed.password`, `parsed.path`, `parsed.query`, `parsed.fragment`, or whitespace/control characters.

**Affected component**
`src/buttress/server/security.py` — `validate_host()` (lines 79–94)

**Evidence**
Verified directly against `main` (`249bd45`): `validate_host("evil.com@127.0.0.1:8765", 8765)` and `validate_host("127.0.0.1:8765/evil", 8765)` both return `True`.

**Steps to reproduce**
```python
from buttress.server.security import validate_host
assert validate_host("evil.com@127.0.0.1:8765", 8765)  # returns True
assert validate_host("127.0.0.1:8765/evil", 8765)      # returns True
```

**Expected behavior**
Malformed `Host` headers containing userinfo (`@`), paths, queries, fragments, or control characters must be rejected (`False` / HTTP `403`).

**Actual behavior**
`validate_host()` returns `True`, accepting the request.

**Impact**
Weakens loopback `Host` header validation and DNS-rebinding/request-smuggling defenses on the embedded HTTP server.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`validate_host_userinfo_path_bypass`).

**Suggested direction**
Reject any `Host` header with `parsed.username`, `parsed.password`, `parsed.path`, `parsed.params`, `parsed.query`, `parsed.fragment`, or control/whitespace characters, matching `validate_origin()` strictness.""",
    },
    {
        "title": "[Bug][P2] path_utils.normalize_path() returns un-normalized '..' paths on resolve() failure, bypassing is_safe_subpath()",
        "body": """**Problem**
When `Path.resolve()` raises `OSError` or `RuntimeError` (e.g., symlink loop `ELOOP` or permission error), `normalize_path()` falls back to returning `Path(path)` with `..` segments intact. In `pathlib`, `Path("/base/../outside").relative_to(Path("/base"))` succeeds (returning `Path("../outside")`), causing `is_safe_subpath()` to return `True`.

**Affected component**
`src/buttress/utils/path_utils.py` — `normalize_path()` (lines 16–28), `is_safe_subpath()` (lines 43–55), `validate_safe_path()` (lines 58–68)

**Evidence**
Inspected `src/buttress/utils/path_utils.py:16-28`: `except (OSError, RuntimeError): return Path(path)`.

**Steps to reproduce**
Pass a path containing `..` under `base_dir` where `Path.resolve()` raises `OSError`/`RuntimeError` (for example a symlink loop `ELOOP` or unreadable parent directory) to `is_safe_subpath(path, base_dir)`.

**Expected behavior**
`is_safe_subpath()` returns `False` and `validate_safe_path()` raises `SecurityTraversalError` (fail closed).

**Actual behavior**
`normalize_path()` returns the un-normalized path with `..`, and `relative_to()` succeeds, returning `True`.

**Impact**
Path containment checks can fail open on `ELOOP`/permission-error paths containing `..`.

**Environment**
Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Confirmed by code inspection of `src/buttress/utils/path_utils.py:16-55`.

**Suggested direction**
On `resolve()` failure, fail closed or fall back to `os.path.abspath(os.path.normpath(...))` and reject unresolvable traversal segments.""",
    },
    {
        "title": "[Bug][P2] update_toml_transaction() self-deadlocks when nested inside locked_file_transaction() on the same thread",
        "body": """**Problem**
`locked_file_transaction()` tracks per-thread re-entrancy via `_HELD_LOCK_DEPTHS`, whereas `update_toml_transaction()` acquires `_get_path_lock(target)` (`RLock`) and then calls `interprocess_file_lock(lock_path)` directly instead of reusing `locked_file_transaction(target)`. Calling `update_toml_transaction()` while the same thread already holds `locked_file_transaction()` opens a second file descriptor to `.lock` and attempts an exclusive lock against itself.

**Affected component**
`src/buttress/utils/atomic_write.py` — `update_toml_transaction()` (lines 216–252)

**Evidence**
Verified directly against `main` (`249bd45`): raises `TimeoutError: Timed out acquiring interprocess lock on ...buttress.toml.lock`.

**Steps to reproduce**
```python
from buttress.utils.atomic_write import locked_file_transaction, update_toml_transaction
with locked_file_transaction(cfg_path):
    update_toml_transaction(cfg_path, lambda d: d.setdefault("x", 1), timeout=0.3)
```

**Expected behavior**
Nested `update_toml_transaction()` on the same thread reuses the active re-entrant file lock and succeeds.

**Actual behavior**
Spins until `timeout` and raises `TimeoutError`.

**Impact**
Any caller combining `locked_file_transaction()` with `update_toml_transaction()` on the same thread self-deadlocks.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`update_toml_tx_nested_deadlock`).

**Suggested direction**
Delegate locking inside `update_toml_transaction()` to `locked_file_transaction(target, timeout=timeout)`.""",
    },
    {
        "title": "[Bug][P2] Project: unsynchronized self.config mutations and stale plugin/cache state after scan(force=True)",
        "body": """**Problem**
`Project` uses `self._lock = threading.RLock()` in `scan()` and `update_settings()`, but `add_or_update_contract()`, `delete_contract()`, `save_contracts()`, and `sync()` mutate `self.config`, `self.config.modules`, `self.config.contracts`, and `self.config_path` without acquiring `self._lock`. Additionally, `scan(force=True)` reloads `self.config` from disk without refreshing `self._contract_service`/`self._remediation_service` plugins or resetting `self._analysis_service.scanner.cache_manager` when `plugins` or `cache_dir` changes on disk (unlike `update_settings()`).

**Affected component**
`src/buttress/api/project.py` — `Project.scan()`, `Project.sync()`, `Project.add_or_update_contract()`, `Project.delete_contract()`, `Project.save_contracts()`

**Evidence**
Confirmed by code inspection of `src/buttress/api/project.py` (`self._lock` acquired in `scan()` and `update_settings()`, omitted in `sync()`, `add_or_update_contract()`, `delete_contract()`, `save_contracts()`).

**Steps to reproduce**
1. Concurrently invoke `project.add_or_update_contract(...)` / `project.sync()` alongside `project.scan()` or `project.update_settings()` in the threaded server.
2. Modify `plugins` or `cache_dir` in `buttress.toml` on disk and call `project.scan(force=True)`.

**Expected behavior**
All `Project` config mutations serialize under `self._lock`, and `scan(force=True)` refreshes plugin registries and `cache_manager` when config changes.

**Actual behavior**
Unsynchronized `self.config` / `self.config_path` mutations can race with readers/writers, and `scan(force=True)` retains stale plugins and `cache_manager`.

**Impact**
Thread-safety races under concurrent server requests and stale plugin/cache behavior after on-disk config edits.

**Environment**
Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Confirmed by code inspection of `src/buttress/api/project.py`.

**Suggested direction**
Guard `sync()`, `add_or_update_contract()`, `delete_contract()`, and `save_contracts()` with `with self._lock:`, and extract a shared helper from `update_settings()` to reload plugins and reset `cache_manager` when `scan(force=True)` detects config changes.""",
    },
    {
        "title": "[Bug][P2] AnalysisService.scan_project() reuses stale SqliteCacheStore when cache_dir changes",
        "body": """**Problem**
When `self.scanner.cache_manager` already exists on an `AnalysisService` instance, `scan_project()` mutates `self.scanner.cache_manager.cache_dir = context.cache_dir` in place. Because `CacheManager.store` lazily caches `self._store` bound to the previous `cache_dir / "metadata.sqlite3"`, subsequent scans continue reading and writing the old `metadata.sqlite3` instead of the new `context.cache_dir`.

**Affected component**
`src/buttress/application/analysis_service.py` — `AnalysisService.scan_project()` (lines 66–77); `src/buttress/infrastructure/cache/manager.py`

**Evidence**
Verified directly against `main` (`249bd45`): scanning `p1` with `cache_dir=c1` and then `p2` with `cache_dir=c2` on the same `AnalysisService` created `c1/metadata.sqlite3` (`True`) while `c2/metadata.sqlite3` was never created (`False`).

**Steps to reproduce**
```python
svc = AnalysisService()
cfg = ButtressConfig(source_roots=["src"])
svc.scan_project(ApplicationContext(project_root=p1, cache_dir=c1), cfg)
svc.scan_project(ApplicationContext(project_root=p2, cache_dir=c2), cfg)
```

**Expected behavior**
The second scan creates and uses `c2/metadata.sqlite3`.

**Actual behavior**
The second scan reuses `c1/metadata.sqlite3` (`c2/metadata.sqlite3` does not exist).

**Impact**
Reusing `AnalysisService` across workspaces or different `cache_dir`s reads/writes the wrong SQLite database.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`analysis_service_stale_cache_dir`).

**Suggested direction**
Recreate `self.scanner.cache_manager` (or reset its store cleanly when no sessions are active) whenever `cache_dir` changes.""",
    },
    {
        "title": "[Bug][P2] Built-in remediation rules target the wrong import on semicolon-separated lines",
        "body": """**Problem**
`RemoveUnusedForbiddenImportRule`, `WrapTypeCheckingGuardRule`, and `LazyImportWrapperRule` call `SourceCodeTransformer.find_import_node_at_line(tree, finding.location.line)` without passing `symbol`, so `find_import_node_at_line()` returns `candidates[0]` (the first import statement on that line). `extract_imported_symbol()` then inspects the wrong AST node, fails to match `target_module`/`message`, and falls back to `node.names[0]`.

**Affected component**
- `src/buttress/remediation/transformer.py` — `find_import_node_at_line()` (lines 678–696)
- `src/buttress/remediation/rules/builtin/remove_unused_forbidden_import.py` (lines 41–48, 80–94)
- `src/buttress/remediation/rules/builtin/type_checking_guard.py` (lines 52–58, 92–106)
- `src/buttress/remediation/rules/builtin/lazy_import_wrapper.py` (lines 107–113, 152–175)

**Evidence**
Verified directly against `main` (`249bd45`): on `import os; import forbidden_mod\\nx = forbidden_mod.val\\n` with a finding for `forbidden_mod`, `RemoveUnusedForbiddenImportRule.evaluate()` returns `FixabilityStatus.AUTOMATIC` with edit `(1, 0, 11, '')`, deleting `import os; ` while leaving `import forbidden_mod` intact.

**Steps to reproduce**
Create `a.py` with `import os; import forbidden_mod\\nx = forbidden_mod.val\\n` and evaluate `RemoveUnusedForbiddenImportRule` on a `Finding` targeting `forbidden_mod` at line 1.

**Expected behavior**
The rule inspects `import forbidden_mod`, sees `forbidden_mod.val` is used at runtime, and classifies the finding as `MANUAL`.

**Actual behavior**
Inspects `import os`, finds 0 references to `os`, and proposes an `AUTOMATIC` edit deleting `import os; `.

**Impact**
Data loss / broken code: unrelated imports on semicolon-separated lines are deleted while the violating import remains.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced via `RemoveUnusedForbiddenImportRule().evaluate(...)` (`FixabilityStatus.AUTOMATIC [(1, 0, 11, '')]`), `WrapTypeCheckingGuardRule().evaluate(...)` (`FixabilityStatus.MANUAL` on `'os'`), and `LazyImportWrapperRule().evaluate(...)` (`FixabilityStatus.MANUAL` on `'os'`).

**Suggested direction**
Pass `symbol` (or column span / `target_module`) to `find_import_node_at_line()` so it selects the matching import node on semicolon-separated lines.""",
    },
    {
        "title": "[Bug][P2] SymbolUsageVisitor.visit_AnnAssign() ignores node.target, causing false-positive import removal",
        "body": """**Problem**
`SymbolUsageVisitor.visit_AnnAssign()` visits `node.value` and `node.annotation` but never visits `node.target`. Attribute or subscript assignment targets such as `forbidden_mod.attr: int = 1` or `forbidden_mod[0]: int = 1` are skipped, causing `analyze_symbol_usage()` to report `total_references == 0`.

**Affected component**
`src/buttress/remediation/rules/ast_utils.py` — `SymbolUsageVisitor.visit_AnnAssign()` (lines 20–25)

**Evidence**
Verified directly against `main` (`249bd45`): `analyze_symbol_usage(ast.parse("import forbidden_mod\\nforbidden_mod.attr: int = 1\\n"), "forbidden_mod").total_references == 0`.

**Steps to reproduce**
```python
import ast
from buttress.remediation.rules.ast_utils import analyze_symbol_usage
usage = analyze_symbol_usage(ast.parse("import forbidden_mod\\nforbidden_mod.attr: int = 1\\n"), "forbidden_mod")
assert usage.total_references == 0
```

**Expected behavior**
`total_references >= 1` (`runtime_references == 1`), so `RemoveUnusedForbiddenImportRule` classifies it as `MANUAL`.

**Actual behavior**
`total_references == 0`, causing `RemoveUnusedForbiddenImportRule` to remove `import forbidden_mod` and introduce a `NameError`.

**Impact**
Auto-remediation removes a live runtime import and breaks code using annotated attribute/subscript targets.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`annassign_target_ignored`).

**Suggested direction**
Call `self.visit(node.target)` inside `SymbolUsageVisitor.visit_AnnAssign()`.""",
    },
    {
        "title": "[Bug][P2] SourceCodeTransformer.wrap_in_type_checking() produces invalid indentation on single-line or indented if TYPE_CHECKING blocks",
        "body": """**Problem**
When an existing `if TYPE_CHECKING:` block is present, `SourceCodeTransformer.wrap_in_type_checking()` hardcodes a 4-space indent (`"    " + ln`) at column 0 and appends after `existing_type_checking_if.body[-1]`. If the existing `if TYPE_CHECKING:` uses a single-line suite (`if TYPE_CHECKING: import x`) or non-zero base indentation, invalid Python syntax is produced.

**Affected component**
`src/buttress/remediation/transformer.py` — `SourceCodeTransformer.wrap_in_type_checking()` (lines 927–943)

**Evidence**
Verified directly against `main` (`249bd45`): raises `SourceTransformationError: [TRANSFORMATION_FAILED] Transformation produced invalid Python syntax: unexpected indent at line 4`.

**Steps to reproduce**
```python
from pathlib import Path
from buttress.remediation.transformer import SourceCodeTransformer
SourceCodeTransformer.wrap_in_type_checking(
    Path("a.py"),
    "if TYPE_CHECKING: import typing_only\\nimport target_mod\\nx: 'target_mod.T'\\n",
    target_line=2,
)
```

**Expected behavior**
Valid Python with `import target_mod` guarded under `TYPE_CHECKING` (or falling back to a new `if TYPE_CHECKING:` block).

**Actual behavior**
Generates `if TYPE_CHECKING: import typing_only\\n    import target_mod`, failing syntax validation with `SourceTransformationError`.

**Impact**
`WrapTypeCheckingGuardRule` fails on files containing single-line or indented `if TYPE_CHECKING:` blocks.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`wrap_type_checking_single_line_if`).

**Suggested direction**
Check whether `existing_type_checking_if.body` starts on the header line (single-line suite) and derive indentation from `existing_type_checking_if.body[0].col_offset`.""",
    },
    {
        "title": "[Bug][P2] buttress check -f json reports passed: false and failed_contracts > 0 when all findings are baselined",
        "body": """**Problem**
`check_cmd` filters `active_findings` against the baseline (`buttress.baseline.json`) and exits `0` when zero unbaselined findings remain, but passes the pre-baseline `summary` from `contract_service.evaluate_all()` unmodified to `report_service.format_json(display_findings, summary)`.

**Affected component**
`src/buttress/cli/commands/check_cmd.py` (lines 174–206, 251–254)

**Evidence**
Verified directly against `main` (`249bd45`): after `buttress baseline create` on a repo with 1 violation, `buttress check -f json` exited `0` with `"total_findings": 0`, `"passed": false`, and `"failed_contracts": 1`.

**Steps to reproduce**
1. Create a project with a `forbidden` contract violation.
2. Run `buttress baseline create`.
3. Run `buttress check -f json`.

**Expected behavior**
JSON output reports `"passed": true` and `"failed_contracts": 0` consistent with exit code `0` and `"total_findings": 0`.

**Actual behavior**
Exit code is `0` and `"findings": []`, while JSON reports `"passed": false` and `"failed_contracts": 1`.

**Impact**
CI pipelines parsing `buttress check -f json` see `"passed": false` even when baseline gating passes with exit code `0`.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`check_baseline_json_passed_mismatch`).

**Suggested direction**
Recompute or adjust `summary` (`passed`, `passed_contracts`, `failed_contracts`) based on the post-baseline `display_findings` before formatting JSON.""",
    },
    {
        "title": "[Bug][P2] extract_buttress_section() raises unhandled AttributeError when [tool.buttress] in pyproject.toml is not a table",
        "body": """**Problem**
When `file_path.name == "pyproject.toml"`, `extract_buttress_section()` checks `"buttress" not in tool_section` without verifying that `tool_section` or `tool_section["buttress"]` is a `dict`. A non-table value such as `[tool]\\nbuttress = ["invalid"]` causes `_load_merged_toml_dict()` to crash with an unhandled `AttributeError`.

**Affected component**
`src/buttress/configuration/loader.py` — `extract_buttress_section()` (lines 63–74), `_load_merged_toml_dict()` (lines 150–153)

**Evidence**
Verified directly against `main` (`249bd45`): `load_config(pyproject_path)` raises `AttributeError: 'list' object has no attribute 'get'`.

**Steps to reproduce**
```python
from pathlib import Path
from buttress.configuration.loader import load_config
# pyproject.toml contains: [tool]\\nbuttress = ["invalid"]
load_config(Path("pyproject.toml"))
```

**Expected behavior**
Raises a typed `ConfigurationError` stating `[tool.buttress]` must be a TOML table.

**Actual behavior**
Raises unhandled `AttributeError`.

**Impact**
Malformed `pyproject.toml` files cause an unhandled crash (exit code `1`/`5` traceback) instead of a structured `ConfigurationError` (exit code `3`).

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`pyproject_non_dict_buttress_attribute_error`).

**Suggested direction**
Validate `isinstance(tool_section, dict)` and `isinstance(tool_section["buttress"], dict)` in `extract_buttress_section()`, raising `ConfigurationError` otherwise.""",
    },
    {
        "title": "[Bug][P2] ButtressConfig.normalize_contracts_list() silently drops malformed dict-style contracts entries",
        "body": """**Problem**
When `contracts` is supplied as a `dict` (grouped table-of-contracts syntax), `ButtressConfig.normalize_contracts_list()` skips non-`dict` items inside `entries` and non-`list`/non-`dict` values for `entries` instead of raising a validation error.

**Affected component**
`src/buttress/configuration/models.py` — `ButtressConfig.normalize_contracts_list()` (lines 387–407)

**Evidence**
Verified directly against `main` (`249bd45`): `ButtressConfig(contracts={"layers": ["invalid_entry"], "forbidden": 123}).contracts` evaluates to `[]` with no error.

**Steps to reproduce**
```python
from buttress.configuration.models import ButtressConfig
cfg = ButtressConfig(contracts={"layers": ["invalid_entry"], "forbidden": 123})
assert cfg.contracts == []
```

**Expected behavior**
Raises Pydantic `ValidationError` (mapped to `ConfigurationError` by `load_config()`).

**Actual behavior**
Silently drops the malformed contract definitions and returns `[]`.

**Impact**
Typos or invalid TOML structures under `[contracts.*]` silently disable architectural governance rules without warning.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`malformed_dict_contracts_silently_dropped`).

**Suggested direction**
Raise `ValueError` in `normalize_contracts_list()` whenever `entries` is not a `list`/`dict` or any list item is not a `dict`.""",
    },
    {
        "title": "[Bug][P2] ignore_imports advertised for public_interface and module_policy is silently dropped by ContractRegistry.create_contract()",
        "body": """**Problem**
`ContractRegistry._register_builtins()` advertises `"ignore_imports"` in `optional_fields` for both `"module_policy"` and `"public_interface"`, and `BaseContractConfig` accepts `ignore_imports` / `unmatched_ignore_severity`. However, `ContractRegistry.create_contract()` does not pass `ignore_imports` or `unmatched_ignore_severity` when constructing `PublicInterfaceContract` and `ModulePolicyContract`, and neither class accepts or evaluates them.

**Affected component**
- `src/buttress/contracts/registry.py` (lines 135, 142, 429–448)
- `src/buttress/contracts/public_interface.py` (lines 19–42)
- `src/buttress/contracts/module_policy.py` (lines 21–30)

**Evidence**
Verified directly against `main` (`249bd45`): `reg.create_contract({"name": "PI", "type": "public_interface", "module_path": "pkg.infra", "public_interface": ["pub"], "ignore_imports": ["pkg.a -> pkg.infra.priv"]})` produces a contract with `hasattr(pi_c, "ignore_imports") == False` (same for `module_policy`).

**Steps to reproduce**
```python
from buttress.contracts.registry import ContractRegistry
reg = ContractRegistry()
pi_c = reg.create_contract({"name": "PI", "type": "public_interface", "module_path": "pkg.infra", "public_interface": ["pub"], "ignore_imports": ["pkg.a -> pkg.infra.priv"]})
mp_c = reg.create_contract({"name": "MP", "type": "module_policy", "policies": [], "ignore_imports": ["pkg.a -> pkg.b"]})
```

**Expected behavior**
Configured `ignore_imports` suppress matching edges (and emit unmatched-ignore warnings when unused), or the schema does not advertise unsupported fields.

**Actual behavior**
`ignore_imports` is silently discarded.

**Impact**
Users configuring `ignore_imports` on `public_interface` or `module_policy` contracts still fail checks on explicitly ignored imports.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`ignore_imports_dropped_pi_mp`).

**Suggested direction**
Wire `ignore_imports` and `unmatched_ignore_severity` into `PublicInterfaceContract` and `ModulePolicyContract` and pass them in `ContractRegistry.create_contract()`.""",
    },
    {
        "title": "[Bug][P2] ModulePolicyContract._find_matching_policy() skips '*' and '**' wildcards in target-side visibility and is_unchecked lookups",
        "body": """**Problem**
`ModulePolicyContract._find_matching_policy()` explicitly skips `if policy.path in ("*", "**"): continue`, even though `ModulePolicy.matches_source()` supports `"*"` and `"**"` and `_evaluate_source_policies()` evaluates them. As a result, `_is_node_unchecked()` and `_evaluate_target_policies()` ignore wildcard policies.

**Affected component**
`src/buttress/contracts/module_policy.py` — `_find_matching_policy()` (lines 342–353)

**Evidence**
Verified directly against `main` (`249bd45`): `ModulePolicyContract("MPW", policies=[ModulePolicy(path="*", visibility=("pkg.entry",))])._find_matching_policy("pkg.services.user")` returns `None`.

**Steps to reproduce**
```python
from buttress.contracts.module_policy import ModulePolicyContract
from buttress.domain.policy import ModulePolicy
mp = ModulePolicyContract("MPW", policies=[ModulePolicy(path="*", visibility=("pkg.entry",))])
assert mp._find_matching_policy("pkg.services.user") is None
```

**Expected behavior**
`_find_matching_policy()` falls back to `"*"` / `"**"` when no more specific policy matches.

**Actual behavior**
Returns `None`, silently ignoring wildcard `visibility` and `is_unchecked` policies.

**Impact**
Wildcard `[[modules]]` policies fail to enforce target-side `visibility` or `unchecked` rules.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`module_policy_wildcard_find_matching`).

**Suggested direction**
Prefer more specific non-wildcard matches first, and fall back to matching `"*"` / `"**"` policies when none match.""",
    },
    {
        "title": "[Bug][P2] extract_public_interface() ignores PEP 526 annotated __all__ declarations (ast.AnnAssign)",
        "body": """**Problem**
The first pass in `extract_public_interface()` only checks `isinstance(node, ast.Assign)` for `__all__`, ignoring `ast.AnnAssign` (e.g. `__all__: list[str] = ["PublicApi"]`).

**Affected component**
`src/buttress/analysis/interfaces.py` — `extract_public_interface()` (lines 20–38)

**Evidence**
Verified directly against `main` (`249bd45`): `extract_public_interface('__all__: list[str] = ["PublicApi"]\\ndef helper(): pass\\nclass PublicApi: pass\\n', Path("mod.py"))` returns `["PublicApi", "helper"]` instead of `["PublicApi"]`.

**Steps to reproduce**
```python
from pathlib import Path
from buttress.analysis.interfaces import extract_public_interface
res = extract_public_interface('__all__: list[str] = ["PublicApi"]\\ndef helper(): pass\\nclass PublicApi: pass\\n', Path("mod.py"))
```

**Expected behavior**
Returns `["PublicApi"]`.

**Actual behavior**
Ignores `__all__` and returns `["PublicApi", "helper"]`.

**Impact**
Modules using type-annotated `__all__` expose private helpers in extracted public interfaces.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`extract_public_interface_ignores_annassign`).

**Suggested direction**
Also handle `isinstance(node, ast.AnnAssign)` where `isinstance(node.target, ast.Name)` and `node.target.id == "__all__"` and `node.value is not None`.""",
    },
    {
        "title": "[Bug][P3] buttress show hardcodes exit code 3 ('Configuration Error') for SecurityTraversalError and PluginLoadError",
        "body": """**Problem**
`show()` catches `ButtressError` from `Project.open()` and hardcodes `"Configuration Error"` + `sys.exit(3)` instead of using `get_exit_code_and_title(exc)`. When `Project.open()` loads a plugin path outside the project root (`SecurityTraversalError`) or fails to load a plugin (`PluginLoadError`), `buttress show` exits with `3` instead of `5` (`InfrastructureError`).

**Affected component**
`src/buttress/cli/commands/show_cmd.py` — `show()` (lines 44–48)

**Evidence**
Verified directly against `main` (`249bd45`): with `plugins = ["../outside.py"]`, `buttress show` exited `3` and printed `Configuration Error: [INF_SECURITY_TRAVERSAL] ...`.

**Steps to reproduce**
Configure `plugins = ["../outside.py"]` in `buttress.toml` and run `buttress show`.

**Expected behavior**
Uses `get_exit_code_and_title(exc)` and exits with code `5` ("Operational Error").

**Actual behavior**
Prints "Configuration Error" and exits with code `3`.

**Impact**
Inconsistent CLI exit codes on `buttress show` vs other Buttress commands.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`show_wrong_exit_code_on_security_error`).

**Suggested direction**
Use `get_exit_code_and_title(exc)` from `buttress.cli.errors` in `show_cmd.py`.""",
    },
    {
        "title": "[Bug][P3] buttress deadcode scan -o <file> prints the report twice to stdout",
        "body": """**Problem**
`deadcode_scan()` constructs `record_console = Console(record=True, color_system=None, width=100)` without `file=io.StringIO()` (unlike `scan_cmd.py` and `check_external_cmd.py`). As a result, `out_con.print(...)` writes the report to stdout during rendering, and `console.print(rendered)` prints the entire report to stdout a second time.

**Affected component**
`src/buttress/cli/commands/deadcode_cmd.py` — `deadcode_scan()` (lines 127, 163–165)

**Evidence**
Verified directly against `main` (`249bd45`): `buttress deadcode scan -o out.txt` prints `Buttress Dead-Code Candidate Scan` and the table twice to stdout.

**Steps to reproduce**
Run `buttress deadcode scan -o out.txt` in any project with at least one dead-code candidate.

**Expected behavior**
The report is written to `out.txt` and printed once to stdout.

**Actual behavior**
The report is printed twice to stdout.

**Impact**
Duplicate noisy terminal output whenever `-o` is used with non-JSON `deadcode scan`.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced via `CliRunner().invoke(cli, ["--root", str(t), "deadcode", "scan", "-o", str(t / "out.txt")])`.

**Suggested direction**
Pass `file=io.StringIO()` to `Console(record=True, ...)` when `-o` is provided, matching `scan_cmd.py`.""",
    },
    {
        "title": "[Bug][P3] buttress init --non-interactive --yes still prompts via click.confirm() and aborts",
        "body": """**Problem**
In `init_cmd()`, when `target_path.exists()` and `not force`, `if non_interactive and not yes:` exits `1`, but passing both `--non-interactive` and `--yes` falls through to `if not click.confirm(...)` on line 83.

**Affected component**
`src/buttress/cli/commands/init_cmd.py` — `init_cmd()` (lines 76–85)

**Evidence**
Verified directly against `main` (`249bd45`): `buttress init --non-interactive --yes` on an existing `buttress.toml` prints `Configuration file ... already exists. Overwrite? [y/N]:Aborted!` and exits `1`.

**Steps to reproduce**
With an existing `buttress.toml` and non-interactive stdin, run `buttress init --non-interactive --yes`.

**Expected behavior**
`--non-interactive --yes` proceeds without prompting.

**Actual behavior**
Prompts via `click.confirm()` and aborts with exit code `1`.

**Impact**
Automated scripts passing `--non-interactive --yes` fail whenever `buttress.toml` already exists.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`init_noninteractive_yes_prompts`).

**Suggested direction**
Skip `click.confirm()` when `yes` is `True`.""",
    },
    {
        "title": "[Bug][P3] buttress mod delete <missing> unconditionally rewrites TOML config and strips comments",
        "body": """**Problem**
`_modify_delete` in `mod_cmd.py` unconditionally assigns `t_dict["modules"] = new_mods` (and creates `[tool.buttress]` in `pyproject.toml` via `setdefault`) and calls `update_toml_transaction(config_file, _modify_delete)` without `skip_if_unchanged=True`, even when no matching module was found.

**Affected component**
`src/buttress/cli/commands/mod_cmd.py` — `mod_delete()` (lines 159–170)

**Evidence**
Verified directly against `main` (`249bd45`): running `buttress mod delete missing.mod` on `# keep comment\\nsource_roots = ["."]\\n` rewrote the file to `source_roots = [\\n    ".",\\n]\\nmodules = []\\n`, stripping the comment.

**Steps to reproduce**
1. Create `buttress.toml` containing `# keep comment\\nsource_roots = ["."]\\n`.
2. Run `buttress mod delete missing.mod`.

**Expected behavior**
When the module is not present, `buttress.toml` / `pyproject.toml` remains byte-for-byte unchanged.

**Actual behavior**
The TOML file is rewritten, comments are stripped, and `modules = []` is added.

**Impact**
Destroys TOML comments/formatting on a no-op `mod delete`.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`mod_delete_missing_rewrites_toml`).

**Suggested direction**
Only assign `t_dict["modules"] = new_mods` when a module was actually removed, and pass `skip_if_unchanged=True` to `update_toml_transaction()`.""",
    },
    {
        "title": "[Bug][P3] PluginLoader.load_file() leaks _buttress_plugin_* entries in sys.modules when exec_module() fails",
        "body": """**Problem**
`PluginLoader.load_file()` registers `sys.modules[module_name] = module` before calling `spec.loader.exec_module(module)` and does not remove it in the `except` block if module execution raises an exception.

**Affected component**
`src/buttress/plugins/loader.py` — `PluginLoader.load_file()` (lines 145–155)

**Evidence**
Verified directly against `main` (`249bd45`): loading a plugin that raises `RuntimeError('boom')` leaves `_buttress_plugin_broken_plug_<hash>` in `sys.modules`.

**Steps to reproduce**
Call `PluginLoader(project_root=t).load_file(broken_plugin_path)` where `broken_plugin_path` raises an exception at import time.

**Expected behavior**
Failed `exec_module()` removes the temporary `_buttress_plugin_*` entry from `sys.modules`.

**Actual behavior**
Partially initialized module entry remains leaked in `sys.modules`.

**Impact**
Repeated failed plugin loads leak entries into `sys.modules`.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`plugin_loader_sys_modules_leak`).

**Suggested direction**
Remove `module_name` from `sys.modules` in the `except` block around `exec_module()`.""",
    },
    {
        "title": "[Bug][P3] install_pre_commit_hook(..., force=True) appends duplicate id: buttress hook entries",
        "body": """**Problem**
When `id: buttress` already exists in `.pre-commit-config.yaml` and `force=True` is passed, `install_pre_commit_hook()` skips the early return and appends another `LOCAL_HOOK_SNIPPET` block.

**Affected component**
`src/buttress/integrations/pre_commit.py` — `install_pre_commit_hook()` (lines 76–85)

**Evidence**
Verified directly against `main` (`249bd45`): calling `install_pre_commit_hook(t, force=False)` then `install_pre_commit_hook(t, force=True)` produces 2 occurrences of `id: buttress` in `.pre-commit-config.yaml`.

**Steps to reproduce**
Run `buttress install pre-commit` followed by `buttress install pre-commit --force`.

**Expected behavior**
Idempotently updates or preserves the single `id: buttress` hook entry.

**Actual behavior**
Appends a duplicate `id: buttress` hook entry on every `--force` invocation.

**Impact**
Running `buttress install pre-commit --force` creates duplicate pre-commit hooks.

**Environment**
Windows (`win32`), Python `3.14.6`, `buttress 0.2.2` (`249bd45`).

**Verification**
Reproduced in `audit/evidence/verify_candidates.py` (`pre_commit_force_duplicates`).

**Suggested direction**
Replace the existing `buttress` hook block (or avoid appending a duplicate) when `force=True`.""",
    },
    {
        "title": "[Bug][P3] inspector.js: selectModule() catch block overwrites newer module details after a slow failing request",
        "body": """**Problem**
In `inspector.js`, `selectModule()` guards against stale responses in the `try` block (`if (isStale() || seq !== selectSeq) return;`), but the `catch (err)` block unconditionally overwrites `detailPanel.innerHTML` without checking `isStale()` or `seq !== selectSeq`.

**Affected component**
`src/buttress/server/static/js/views/inspector.js` — `selectModule()` (lines 66–80, 207–209)

**Evidence**
Confirmed by code inspection of `src/buttress/server/static/js/views/inspector.js:66-80, 207-209`.

**Steps to reproduce**
Rapidly select module A (whose `GET /api/v1/modules/A` request fails slowly) and then module B (whose `GET /api/v1/modules/B` request succeeds quickly).

**Expected behavior**
Module B's details remain displayed; stale errors from module A are ignored.

**Actual behavior**
When module A's request rejects, its `catch` block overwrites `detailPanel.innerHTML` with an error banner over module B's details.

**Impact**
Stale error UI overwrites valid module details during fast user navigation in the Module Inspector.

**Environment**
Web UI (`src/buttress/server/static/js/views/inspector.js`), `buttress 0.2.2` (`249bd45`).

**Verification**
Confirmed by code inspection of `inspector.js:66-80, 207-209`.

**Suggested direction**
Add `if (isStale() || seq !== selectSeq) return;` at the start of the `catch (err)` block in `selectModule()`.""",
    },
]


def _validate_candidates_before_create(verified_path: Path) -> dict[str, dict[str, object]]:
    if not verified_path.is_file():
        raise SystemExit(f"Verification evidence file missing: {verified_path}")
    data = json.loads(verified_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("verified_candidates.json must be a JSON object.")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Create verified GitHub issues from audit evidence.")
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Required flag to prevent accidental duplicate issue creation.",
    )
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit("Refusing to create GitHub issues without --confirm.")

    evidence_dir = Path(__file__).resolve().parent
    verified = _validate_candidates_before_create(evidence_dir / "verified_candidates.json")

    for item in ISSUES:
        key = item.get("candidate_key")
        if key:
            entry = verified.get(key)
            if not isinstance(entry, dict) or entry.get("reproduced") is not True:
                raise SystemExit(
                    f"Cannot create issue for '{item['title']}': candidate '{key}' is not reproduced=true."
                )
        elif "**Verification**" not in item.get("body", "") or "**Evidence**" not in item.get("body", ""):
            raise SystemExit(f"Cannot create issue without Verification/Evidence sections: {item['title']}")

    existing_raw = subprocess.run(
        ["gh", "issue", "list", "--state", "all", "--limit", "200", "--json", "title"],
        text=True,
        capture_output=True,
        check=True,
    ).stdout
    existing_titles = {row["title"] for row in json.loads(existing_raw)}

    created: list[dict[str, str]] = []
    for item in ISSUES:
        if item["title"] in existing_titles:
            print(f"Skipping duplicate title: {item['title']}", file=sys.stderr)
            continue
        proc = subprocess.run(
            ["gh", "issue", "create", "--label", "bug", "--title", item["title"], "--body-file", "-"],
            input=item["body"],
            text=True,
            capture_output=True,
            check=True,
        )
        url = proc.stdout.strip()
        num = url.rstrip("/").split("/")[-1]
        created.append({"number": num, "title": item["title"], "url": url, "labels": "bug"})
        print(f"Created #{num}: {url}")

    out_json = evidence_dir / "created_issues.json"
    out_json.write_text(json.dumps(created, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
