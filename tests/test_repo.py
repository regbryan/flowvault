import subprocess
from pathlib import Path
import pytest
from unittest.mock import patch, MagicMock
import repo


def test_ensure_cloned_clones_when_absent(tmp_path):
    clone_path = tmp_path / "repo"
    with patch("repo.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0)
        repo.ensure_cloned("https://github.com/fake/repo.git", clone_path)
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "clone" in args


def test_ensure_cloned_skips_when_present(tmp_path):
    clone_path = tmp_path / "repo"
    clone_path.mkdir()
    (clone_path / ".git").mkdir()
    with patch("repo.subprocess.run") as mock_run:
        repo.ensure_cloned("https://github.com/fake/repo.git", clone_path)
        mock_run.assert_not_called()


def test_pull_runs_git_pull(tmp_path):
    clone_path = tmp_path / "repo"
    clone_path.mkdir()
    with patch("repo.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="Already up to date.")
        result = repo.pull(clone_path)
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        assert "pull" in args
        assert result == "Already up to date."
