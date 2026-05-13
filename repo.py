import subprocess
from pathlib import Path


def ensure_cloned(repo_url: str, local_path: Path) -> None:
    """Clone repo_url into local_path if not already cloned."""
    if (local_path / ".git").exists():
        return
    subprocess.run(
        ["git", "clone", repo_url, str(local_path)],
        check=True,
        capture_output=True,
        text=True,
    )


def pull(local_path: Path) -> str:
    """Run git pull in local_path. Returns stdout."""
    result = subprocess.run(
        ["git", "-C", str(local_path), "pull"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()
