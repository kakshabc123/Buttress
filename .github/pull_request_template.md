## Summary

<!-- Describe what this pull request changes and why. Link any relevant GitHub issues. -->

Fixes #

## Change Type

- [ ] Bug fix (non-breaking fix for a verified defect)
- [ ] New feature / enhancement
- [ ] Contract evaluator or remediation rule update
- [ ] Documentation or changelog update
- [ ] Packaging, CI, or developer tooling

## Verification Checklist

- [ ] `uv run ruff check src tests` passes with zero errors
- [ ] `uv run mypy src/buttress` passes with zero errors
- [ ] `uv run pytest tests/unit` passes locally
- [ ] Updated Playwright browser tests (`tests/e2e/test_browser_audit.py`) if server/UI changed
- [ ] Added or updated regression tests covering the behavioral change
- [ ] Updated relevant files in `docs/` and `CHANGELOG.md` when behavior, CLI, or schemas changed

## AI-Assisted Contribution Disclosure

<!-- Per CONTRIBUTING.md, disclose AI assistance transparently and confirm human verification. -->

- [ ] **No AI tools** were used for the changes in this PR
- [ ] **AI tools were used**, and I have personally reviewed every modified line, verified all claims against actual test/command outputs, and confirm compliance with the AI-assisted rules in `CONTRIBUTING.md`
