"""Git version control adapter for differential and test impact analysis."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional

from buttress.domain.exceptions import VcsError
from buttress.domain.module import Project


def _validate_git_ref(ref: str) -> str:
    """Reject empty refs, null bytes, and flag-like prefixes starting with '-'."""
    cleaned = ref.strip()
    if not cleaned or cleaned.startswith("-") or "\x00" in cleaned:
        raise VcsError(command="git diff", reason=f"Invalid git revision reference: '{ref}'")
    return cleaned


class GitAdapter:
    """Subprocess-backed Git adapter for querying changed files and revisions."""

    def __init__(self, git_binary: Optional[str] = None) -> None:
        self.git_binary = git_binary or shutil.which("git") or "git"

    def _run_git(self, repo_dir: Path, args: list[str], *, strip_output: bool = True) -> str:
        """Run git command and return standard output or raise VcsError."""
        try:
            result = subprocess.run(
                [self.git_binary] + args,
                cwd=repo_dir,
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout.strip() if strip_output else result.stdout
        except (subprocess.CalledProcessError, FileNotFoundError, OSError) as exc:
            msg = exc.stderr if isinstance(exc, subprocess.CalledProcessError) else str(exc)
            raise VcsError(
                command=f"git {' '.join(args)}",
                reason=msg.strip() if msg else "Command failed",
            ) from exc

    def is_git_repository(self, repo_dir: Path) -> bool:
        """Check if repo_dir is inside a valid git working tree."""
        try:
            out = self._run_git(repo_dir, ["rev-parse", "--is-inside-work-tree"])
            return out.lower() == "true"
        except (VcsError, Exception):
            return False

    def get_head_commit(self, repo_dir: Path) -> str:
        """Return the current HEAD commit SHA."""
        return self._run_git(repo_dir, ["rev-parse", "HEAD"])

    def get_changed_files(
        self,
        repo_dir: Path,
        base_ref: str = "HEAD~1",
        head_ref: str = "HEAD",
    ) -> list[Path]:
        """Return changed paths; raise VcsError for invalid refs or failed comparisons."""
        safe_base = _validate_git_ref(base_ref)
        safe_head = _validate_git_ref(head_ref)
        resolved_root = repo_dir.resolve()
        try:
            out = self._run_git(resolved_root, ["diff", "--name-only", f"{safe_base}...{safe_head}"])
            lines = [line.strip() for line in out.splitlines() if line.strip()]
            return [(resolved_root / line).resolve() for line in lines]
        except VcsError as merge_base_error:
            # Fallback to direct two-dot diff
            try:
                out = self._run_git(resolved_root, ["diff", "--name-only", safe_base, safe_head])
                lines = [line.strip() for line in out.splitlines() if line.strip()]
                return [(resolved_root / line).resolve() for line in lines]
            except VcsError as direct_diff_error:
                raise direct_diff_error from merge_base_error

    def get_uncommitted_changes(self, repo_dir: Path) -> list[Path]:
        """Return list of modified files in working directory or index."""
        resolved_root = repo_dir.resolve()
        try:
            out = self._run_git(resolved_root, ["status", "--porcelain"], strip_output=False)
            changed: list[Path] = []
            for line in out.splitlines():
                if len(line) > 3:
                    path_str = line[3:].strip()
                    if " -> " in path_str:
                        path_str = path_str.split(" -> ", 1)[1].strip()
                    if len(path_str) >= 2 and path_str[0] == '"' and path_str[-1] == '"':
                        path_str = path_str[1:-1]
                    candidate = (resolved_root / path_str).resolve()
                    if path_str.endswith("/") and candidate.is_dir():
                        changed.extend(sorted(p.resolve() for p in candidate.rglob("*.py")))
                    else:
                        changed.append(candidate)
            return changed
        except VcsError:
            return []

    def map_files_to_modules(self, changed_files: list[Path], project: Project) -> set[str]:
        """Map changed file paths to corresponding Python module names within project."""
        changed_mods: set[str] = set()

        for f_path in changed_files:
            posix_path = f_path.resolve().as_posix()
            for mod_name, module in project.modules.items():
                for s_file in module.source_files:
                    if s_file.path.resolve().as_posix() == posix_path:
                        changed_mods.add(mod_name)
                        break

        return changed_mods
