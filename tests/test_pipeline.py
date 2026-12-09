import subprocess
from pathlib import Path

from proofreview.pipeline import ReviewPipeline


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], text=True, capture_output=True, check=True)
    return result.stdout.strip()


def test_pipeline_reviews_real_commits(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    (repo / "client.py").write_text("import requests\n", encoding="utf-8")
    git(repo, "add", "client.py")
    git(repo, "commit", "-m", "base")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "client.py").write_text("import requests\nresponse = requests.get(url)\n", encoding="utf-8")
    git(repo, "add", "client.py")
    git(repo, "commit", "-m", "add client")
    head = git(repo, "rev-parse", "HEAD")

    result = ReviewPipeline().review(repo, base, head)
    assert result.status == "completed"
    assert result.coverage.reviewed_files == 1
    assert len(result.findings) == 1
    assert result.findings[0].location.start_line == 2
    assert list((repo / ".proofreview" / "runs").glob("*.json"))
