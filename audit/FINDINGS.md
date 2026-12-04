# Audit Findings Summary

## 1. Confirmed Bugs Filed on GitHub (21 Issues: #104–#124)
See `audit/GITHUB_ISSUES.md` for the full table of all 21 confirmed, previously unreported defects (1 P1 Security, 13 P2, 7 P3).

## 2. Investigation Items (Unverified / Needs Product Decision)
- **Hierarchical `ModulePolicyContract._evaluate_source_policies()` vs `_find_matching_policy()` (`src/buttress/contracts/module_policy.py:101-120`):** `_evaluate_target_policies()` and `_is_node_unchecked()` select only the most specific matching policy via `_find_matching_policy()`, whereas `_evaluate_source_policies()` evaluates every ancestor policy whose `matches_source(n)` is `True` (skipping intra-policy edges). This should be clarified in docs/tests before deciding whether child policies should override ancestor `depends_on` rules for external targets.

## 3. Candidates Tested and Found NOT to Be Bugs (Refuted During Verification)
- `SemanticImportTransformer.transform()` on `x = 1; import old_mod`: preserved `x = 1; import new_mod\n` cleanly.
- `patch_toml_keys_preserving_comments()` on `guidance = '"""'\nstrict = true\n`: produced `guidance = "ok"\nstrict = false\n` cleanly.
- `check-external` exit code `0` on `uninstalled_modules` without `--strict`: intentional per #49 (`--strict` exits `1`).
