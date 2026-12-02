"""Git version control adapter for differential and test impact analysis."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from buttress.domain.exceptions import VcsError
from buttress.domain.module import Project


@dataclass(frozen=True)
class GitFileChange:
    """A path change reported by Git, including both sides of a detected rename."""

    status: str
    old_path: Optional[Path]
    new_path: Optional[Path]

    @property
    def paths(self) -> tuple[Path, ...]:
        """Return the distinct paths involved in this change."""
        if self.old_path is None:
            return (self.new_path,) if self.new_path is not None else ()
        if self.new_path is None or self.new_path == self.old_path:
            return (self.old_path,)
        return (self.old_path, self.new_path)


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
                encoding="utf-8",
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
        return [
            path
            for change in self.get_changed_file_changes(repo_dir, base_ref, head_ref)
            for path in (change.new_path or change.old_path,)
            if path is not None
        ]

    def _resolve_git_root(self, repo_dir: Path) -> Path:
        """Resolve the Git repository top-level directory for ``repo_dir``."""
        top_level = self._run_git(repo_dir, ["rev-parse", "--show-toplevel"])
        return Path(top_level).resolve()

    def get_changed_file_changes(
        self,
        repo_dir: Path,
        base_ref: str = "HEAD~1",
        head_ref: str = "HEAD",
    ) -> list[GitFileChange]:
        """Return Git changes with rename and deletion metadata preserved."""
        safe_base = _validate_git_ref(base_ref)
        safe_head = _validate_git_ref(head_ref)
        resolved_root = repo_dir.resolve()
        try:
            out = self._run_git(
                resolved_root,
                ["diff", "--name-status", "-z", "--find-renames", f"{safe_base}...{safe_head}"],
                strip_output=False,
            )
        except VcsError as merge_base_error:
            # Fallback to direct two-dot diff
            try:
                out = self._run_git(
                    resolved_root,
                    ["diff", "--name-status", "-z", "--find-renames", safe_base, safe_head],
                    strip_output=False,
                )
            except VcsError as direct_diff_error:
                raise direct_diff_error from merge_base_error
        if not out:
            return []
        git_root = self._resolve_git_root(resolved_root)
        return self._parse_file_changes(out, git_root)

    def get_merge_base(self, repo_dir: Path, base_ref: str, head_ref: str) -> str:
        """Return the commit used as the left side of a three-dot comparison."""
        safe_base = _validate_git_ref(base_ref)
        safe_head = _validate_git_ref(head_ref)
        return self._run_git(repo_dir.resolve(), ["merge-base", safe_base, safe_head])

    @staticmethod
    def _parse_file_changes(output: str, repo_root: Path) -> list[GitFileChange]:
        """Parse Git's NUL-delimited name-status output without losing unusual path names."""
        fields = output.split("\0")
        if fields and fields[-1] == "":
            fields.pop()

        changes: list[GitFileChange] = []
        index = 0
        while index < len(fields):
            status = fields[index]
            index += 1
            path_count = 2 if status.startswith(("R", "C")) else 1
            if not status or index + path_count > len(fields):
                raise VcsError(
                    command="git diff --name-status",
                    reason="Git returned malformed changed-file metadata.",
                )

            first_path = (repo_root / fields[index]).resolve()
            index += 1
            if path_count == 2:
                second_path = (repo_root / fields[index]).resolve()
                index += 1
                changes.append(GitFileChange(status, first_path, second_path))
            elif status == "D":
                changes.append(GitFileChange(status, first_path, None))
            else:
                changes.append(GitFileChange(status, None, first_path))

        return changes

    @staticmethod
    def _parse_uncommitted_changes(output: str, repo_root: Path) -> list[GitFileChange]:
        """Parse NUL-delimited porcelain status while preserving rename paths."""
        fields = output.split("\0")
        if fields and fields[-1] == "":
            fields.pop()

        changes: list[GitFileChange] = []
        index = 0
        while index < len(fields):
            entry = fields[index]
            index += 1
            if len(entry) < 4 or entry[2] != " ":
                raise VcsError(
                    command="git status --porcelain",
                    reason="Git returned malformed working-tree status metadata.",
                )

            index_status, worktree_status = entry[0], entry[1]
            status_flags = {index_status, worktree_status}
            new_name = entry[3:]
            if not new_name:
                raise VcsError(
                    command="git status --porcelain",
                    reason="Git returned an empty working-tree path.",
                )

            if "R" in status_flags or "C" in status_flags:
                if index >= len(fields) or not fields[index]:
                    raise VcsError(
                        command="git status --porcelain",
                        reason="Git returned incomplete rename or copy metadata.",
                    )
                old_name = fields[index]
                index += 1
                changes.append(
                    GitFileChange(
                        "R" if "R" in status_flags else "C",
                        (repo_root / old_name).resolve(),
                        (repo_root / new_name).resolve(),
                    )
                )
                continue

            candidate = (repo_root / new_name).resolve()
            if "D" in status_flags:
                changes.append(GitFileChange("D", candidate, None))
            elif new_name.endswith("/") and candidate.is_dir():
                changes.extend(
                    GitFileChange("A", None, path.resolve())
                    for path in sorted(candidate.rglob("*.py"))
                )
            else:
                status = "A" if "A" in status_flags or status_flags == {"?"} else "M"
                changes.append(GitFileChange(status, None, candidate))

        return changes

    def get_uncommitted_file_changes(self, repo_dir: Path) -> list[GitFileChange]:
        """Return working-tree changes with rename and deletion metadata preserved."""
        resolved_root = repo_dir.resolve()
        out = self._run_git(
            resolved_root, ["status", "--porcelain", "-z"], strip_output=False
        )
        if not out:
            return []
        git_root = self._resolve_git_root(resolved_root)
        return self._parse_uncommitted_changes(out, git_root)

    def get_uncommitted_changes(self, repo_dir: Path) -> list[Path]:
        """Return changed paths, retaining both sides of any working-tree rename."""
        return list(
            dict.fromkeys(
                path
                for change in self.get_uncommitted_file_changes(repo_dir)
                for path in change.paths
            )
        )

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
