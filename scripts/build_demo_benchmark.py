"""Build a reproducible Git-based benchmark without downloading external code."""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


CASES = [
    ("request-timeout", "import requests\n", "import requests\nresponse = requests.get(url)\n", True, "reliability"),
    ("shell-injection", "import subprocess\n", "import subprocess\nsubprocess.run(command, shell=True)\n", True, "security"),
    ("dynamic-eval", "value = None\n", "value = eval(user_input)\n", True, "security"),
    ("sql-injection", "def load(cursor, user_id):\n    return None\n", "def load(cursor, user_id):\n    return cursor.execute(f\"SELECT * FROM users WHERE id={user_id}\")\n", True, "security"),
    ("clean-arithmetic", "def add(a, b):\n    return 0\n", "def add(a, b):\n    return a + b\n", False, None),
    ("clean-timeout", "import requests\n", "import requests\nresponse = requests.get(url, timeout=5)\n", False, None),
    ("clean-filter", "items = []\n", "items = [item for item in values if item.active]\n", False, None),
    ("clean-constant", "LIMIT = 5\n", "LIMIT = 10\n", False, None),
]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], text=True, capture_output=True, check=True
    ).stdout.strip()


def build(destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    manifest = []
    for case_id, before, after, expected, category in CASES:
        repo = destination / case_id
        repo.mkdir(exist_ok=True)
        if not (repo / ".git").exists():
            git(repo, "init")
            git(repo, "config", "user.email", "benchmark@proofreview.local")
            git(repo, "config", "user.name", "ProofReview Benchmark")
            (repo / "case.py").write_text(before, encoding="utf-8")
            git(repo, "add", "case.py")
            git(repo, "commit", "-m", "base")
            (repo / "case.py").write_text(after, encoding="utf-8")
            git(repo, "add", "case.py")
            git(repo, "commit", "-m", "change under review")
        head = git(repo, "rev-parse", "HEAD")
        base = git(repo, "rev-parse", "HEAD~1")
        manifest.append({
            "id": case_id, "repository": str(repo.resolve()), "base": base, "head": head,
            "expected_finding": expected, "expected_category": category, "expected_path": "case.py" if expected else None,
        })
    manifest_path = destination / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", type=Path, default=Path(".proofreview/benchmark"))
    args = parser.parse_args()
    print(build(args.destination))


if __name__ == "__main__":
    main()
