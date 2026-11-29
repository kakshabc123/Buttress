"""Post-fix verification engine for validating that remediation resolved violations without regression."""

from __future__ import annotations

import ast
import logging
from typing import Any, Sequence

from buttress.domain.finding import Finding
from buttress.remediation.models import VerificationResult, VerificationStatus

logger = logging.getLogger(__name__)


class PostFixVerifier:
    """Verifies that an applied remediation actually resolved target findings without introducing regressions."""

    @staticmethod
    def verify(
        project: Any,
        target_findings: Sequence[Finding],
        modified_files: Sequence[str],
        prior_findings: Sequence[Finding],
    ) -> VerificationResult:
        """Execute post-fix verification on project."""
        target_fps = {f.fingerprint for f in target_findings if f.fingerprint}
        prior_fps = {f.fingerprint for f in prior_findings if f.fingerprint}

        # 1. Parse verification: ensure all modified files parse as valid Python AST
        for rel_file in modified_files:
            abs_file = (project.root / rel_file).resolve()
            if not abs_file.is_file():
                return VerificationResult(
                    status=VerificationStatus.FAILED,
                    message=f"Verification failed: modified file '{rel_file}' does not exist on disk.",
                )
            try:
                content = abs_file.read_text(encoding="utf-8")
                ast.parse(content)
            except SyntaxError as exc:
                return VerificationResult(
                    status=VerificationStatus.PARSE_FAILURE,
                    message=f"Syntax error in modified file '{rel_file}': {exc.msg} (line {exc.lineno})",
                )
            except Exception as exc:
                return VerificationResult(
                    status=VerificationStatus.FAILED,
                    message=f"Could not read/parse modified file '{rel_file}': {exc}",
                )

        # 2. Rescan project with force=True
        try:
            project.scan(force=True)
            active_violations, _, _ = project.check()
        except Exception as exc:
            logger.error("Re-scan or check failed during post-fix verification: %s", exc)
            return VerificationResult(
                status=VerificationStatus.FAILED,
                message=f"Re-analysis failed: {exc}",
            )

        active_fps = {v.fingerprint for v in active_violations if v.fingerprint}
        active_ids = {v.id for v in active_violations}

        # Include remaining stale inline suppressions if any targeted finding is an audit suppression
        remaining_stale_locs: set[tuple[str, int]] = set()
        if any(f.contract_type == "audit" for f in target_findings) and hasattr(project, "audit_contracts"):
            for supp in project.audit_contracts().get("stale_suppressions", []):
                f_str = str(supp.get("file") or "").replace("\\", "/")
                l_no = int(supp.get("line") or 0)
                if f_str and l_no:
                    remaining_stale_locs.add((f_str, l_no))

        # 3. Check target findings resolution
        resolved_ids: list[str] = []
        remaining_ids: list[str] = []

        for f in target_findings:
            if f.contract_type == "audit" and f.location:
                key = (f.location.file_path.as_posix().replace("\\", "/"), f.location.line)
                if key in remaining_stale_locs:
                    remaining_ids.append(f.id)
                else:
                    resolved_ids.append(f.id)
            elif f.fingerprint and f.fingerprint in active_fps:
                remaining_ids.append(f.id)
            elif f.id in active_ids:
                remaining_ids.append(f.id)
            else:
                resolved_ids.append(f.id)

        # 4. Check for regressions (new violations that did not exist before)
        new_violations: list[dict[str, Any]] = []
        for v in active_violations:
            if v.fingerprint and v.fingerprint not in prior_fps and v.fingerprint not in target_fps:
                new_violations.append(v.to_dict())

        # 5. Classify verification outcome
        if new_violations:
            status = VerificationStatus.REGRESSION_INTRODUCED
            msg = f"Remediation introduced {len(new_violations)} new architectural violation(s)."
        elif remaining_ids and not resolved_ids:
            status = VerificationStatus.VIOLATION_REMAINS
            msg = f"Remediation applied, but violation(s) {remaining_ids} remain active."
        elif remaining_ids and resolved_ids:
            status = VerificationStatus.PARTIAL
            msg = f"Remediation partially resolved violations ({len(resolved_ids)} fixed, {len(remaining_ids)} remaining)."
        else:
            status = VerificationStatus.SUCCESS
            msg = f"Successfully verified: all {len(resolved_ids)} target violation(s) resolved with 0 regressions."

        return VerificationResult(
            status=status,
            target_violations_resolved=resolved_ids,
            target_violations_remaining=remaining_ids,
            new_violations=new_violations,
            message=msg,
        )
