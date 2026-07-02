import shutil
import subprocess
from pathlib import Path

from commit_builder.domain.exceptions import GitRepositoryNotFoundError
from commit_builder.domain.ports.git_port import GitPort
from commit_builder.domain.value_objects.git_change import GitChange


class SubprocessGitAdapter:
    def __init__(self, working_dir: Path | None = None) -> None:
        self._cwd = working_dir or Path.cwd()
        self._git_path = shutil.which("git") or "git"

    def _run(self, *args: str) -> str:
        result = subprocess.run(  # noqa: S603
            [self._git_path, *args],
            capture_output=True,
            text=True,
            cwd=self._cwd,
        )
        return result.stdout.strip()

    def is_git_repository(self) -> bool:
        result = subprocess.run(  # noqa: S603
            [self._git_path, "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            cwd=self._cwd,
        )
        return result.returncode == 0


    def get_changes(self) -> GitChange:
        if not self.is_git_repository():
            raise GitRepositoryNotFoundError(
                f"Not a git repository: {self._cwd}"
            )
        status = self._run("status", "--short")
        diff = self._run("diff")
        staged_diff = self._run("diff", "--staged")
        branch = self._run("branch", "--show-current")
        changed_files = [
            line.strip().split()[-1]
            for line in status.splitlines()
            if line.strip()
        ]
        return GitChange(
            status=status,
            diff=diff,
            staged_diff=staged_diff,
            files_changed=tuple(changed_files),
            branch=branch,
        )

    def get_diff_between_commits(self, hash1: str, hash2: str) -> str:
        from commit_builder.domain.exceptions import InvalidCommitReferenceError

        for h in (hash1, hash2):
            result = subprocess.run(  # noqa: S603
                [self._git_path, "rev-parse", "--verify", "--quiet", f"{h}^{{commit}}"],
                capture_output=True,
                text=True,
                cwd=self._cwd,
            )
            if result.returncode != 0:
                raise InvalidCommitReferenceError(
                    f"Invalid commit reference: {h!r}"
                )
        return self._run("diff", hash1, hash2)


# Ensure protocol compliance
_git_port_compliance: GitPort = SubprocessGitAdapter()
