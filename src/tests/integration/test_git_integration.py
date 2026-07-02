import subprocess
from pathlib import Path

import pytest

from commit_builder.domain.exceptions import (
    GitRepositoryNotFoundError,
    InvalidCommitReferenceError,
)
from commit_builder.infrastructure.adapters.subprocess_git_adapter import (
    SubprocessGitAdapter,
)


@pytest.fixture
def temp_git_repo(tmp_path: Path) -> Path:
    subprocess.run(
        ["git", "init"], cwd=tmp_path, capture_output=True, check=True
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=tmp_path,
        capture_output=True,
        check=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=tmp_path,
        capture_output=True,
        check=True,
    )
    return tmp_path


def test_is_git_repository(tmp_path: Path) -> None:
    non_git_dir = tmp_path / "not_a_git_repo"
    non_git_dir.mkdir()
    adapter_fail = SubprocessGitAdapter(non_git_dir)
    assert adapter_fail.is_git_repository() is False

    git_dir = tmp_path / "a_git_repo"
    git_dir.mkdir()
    subprocess.run(["git", "init"], cwd=git_dir, capture_output=True, check=True)
    adapter_ok = SubprocessGitAdapter(git_dir)
    assert adapter_ok.is_git_repository() is True



def test_get_changes_not_git_repo(tmp_path: Path) -> None:
    non_git_dir = tmp_path / "not_a_git_repo"
    non_git_dir.mkdir()
    adapter = SubprocessGitAdapter(non_git_dir)
    with pytest.raises(GitRepositoryNotFoundError):
        adapter.get_changes()


def test_get_changes_workflow(temp_git_repo: Path) -> None:
    adapter = SubprocessGitAdapter(temp_git_repo)

    changes = adapter.get_changes()
    assert changes.status == ""
    assert changes.diff == ""
    assert changes.staged_diff == ""
    assert len(changes.files_changed) == 0
    assert changes.branch != ""

    test_file = temp_git_repo / "test.txt"
    test_file.write_text("hello world\n")

    changes = adapter.get_changes()
    assert "test.txt" in changes.status
    assert "test.txt" in changes.files_changed
    assert changes.diff == ""
    assert changes.staged_diff == ""

    subprocess.run(["git", "add", "test.txt"], cwd=temp_git_repo, check=True)
    changes = adapter.get_changes()
    assert "test.txt" in changes.status
    assert "test.txt" in changes.files_changed
    assert changes.diff == ""
    assert "hello world" in changes.staged_diff

    subprocess.run(
        ["git", "commit", "-m", "initial commit"],
        cwd=temp_git_repo,
        check=True,
    )
    changes = adapter.get_changes()
    assert changes.status == ""
    assert len(changes.files_changed) == 0

    test_file.write_text("hello world\nmodified line\n")
    changes = adapter.get_changes()
    assert "test.txt" in changes.status
    assert "test.txt" in changes.files_changed
    assert "modified line" in changes.diff
    assert changes.staged_diff == ""


def test_get_diff_between_commits(temp_git_repo: Path) -> None:
    adapter = SubprocessGitAdapter(temp_git_repo)

    file1 = temp_git_repo / "file1.txt"
    file1.write_text("version 1\n")
    subprocess.run(["git", "add", "file1.txt"], cwd=temp_git_repo, check=True)
    subprocess.run(
        ["git", "commit", "-m", "commit 1"], cwd=temp_git_repo, check=True
    )
    hash1 = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=temp_git_repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    file1.write_text("version 2\n")
    subprocess.run(["git", "add", "file1.txt"], cwd=temp_git_repo, check=True)
    subprocess.run(
        ["git", "commit", "-m", "commit 2"], cwd=temp_git_repo, check=True
    )
    hash2 = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=temp_git_repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    diff = adapter.get_diff_between_commits(hash1, hash2)
    assert "-version 1" in diff
    assert "+version 2" in diff


def test_get_diff_between_commits_validation(temp_git_repo: Path) -> None:
    adapter = SubprocessGitAdapter(temp_git_repo)
    with pytest.raises(InvalidCommitReferenceError, match="Invalid commit reference"):
        adapter.get_diff_between_commits("invalid-hash", "another-invalid")

