"""Create a curation queue of likely bug-fix commits from GitHub search results.

This intentionally does not label ground truth automatically. Human verification is required
to avoid benchmark leakage and weak labels.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True, help="owner/repository")
    parser.add_argument("--output", type=Path, default=Path("data/curation-queue.json"))
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required")
    query = f'repo:{args.repo} (fix OR bug OR regression) is:pr is:merged'
    response = httpx.get(
        "https://api.github.com/search/issues",
        params={"q": query, "per_page": min(args.limit, 100), "sort": "updated"},
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        timeout=30,
    )
    response.raise_for_status()
    queue = [{
        "repository": args.repo,
        "pull_request": item["number"],
        "title": item["title"],
        "url": item["html_url"],
        "label_status": "needs_human_review",
        "notes": "",
    } for item in response.json().get("items", [])]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(queue, indent=2), encoding="utf-8")
    print(f"Wrote {len(queue)} candidates to {args.output}")


if __name__ == "__main__":
    main()
