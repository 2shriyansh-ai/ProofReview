from __future__ import annotations

import time
from pathlib import Path

import httpx
import jwt

from .models import Finding, ReviewResult


class GitHubError(RuntimeError):
    pass


class GitHubAppClient:
    def __init__(self, app_id: str, private_key: str, api_url: str = "https://api.github.com"):
        self.app_id = app_id
        self.private_key = private_key
        self.api_url = api_url.rstrip("/")

    @classmethod
    def from_key_file(cls, app_id: str, key_path: Path, api_url: str = "https://api.github.com"):
        return cls(app_id, key_path.read_text(encoding="utf-8"), api_url)

    def app_jwt(self) -> str:
        now = int(time.time())
        return jwt.encode({"iat": now - 60, "exp": now + 540, "iss": self.app_id}, self.private_key, algorithm="RS256")

    def installation_token(self, installation_id: int) -> str:
        response = httpx.post(
            f"{self.api_url}/app/installations/{installation_id}/access_tokens",
            headers=self._headers(self.app_jwt()), timeout=30,
        )
        self._raise(response)
        return response.json()["token"]

    def pull_request(self, token: str, owner: str, repo: str, number: int) -> dict:
        response = httpx.get(
            f"{self.api_url}/repos/{owner}/{repo}/pulls/{number}", headers=self._headers(token), timeout=30
        )
        self._raise(response)
        return response.json()

    def create_check(self, token: str, owner: str, repo: str, result: ReviewResult) -> dict:
        conclusion = "failure" if any(item.severity.value in {"critical", "high"} for item in result.findings) else "neutral"
        summary = (
            f"Reviewed {result.coverage.reviewed_files}/{result.coverage.changed_files} files. "
            f"Found {len(result.findings)} verified issue(s); rejected {len(result.rejected_findings)} candidate(s)."
        )
        response = httpx.post(
            f"{self.api_url}/repos/{owner}/{repo}/check-runs",
            headers=self._headers(token),
            json={
                "name": "ProofReview",
                "head_sha": result.head_sha,
                "status": "completed",
                "conclusion": conclusion,
                "output": {"title": "Evidence-backed code review", "summary": summary},
            },
            timeout=30,
        )
        self._raise(response)
        return response.json()

    def publish_review(self, token: str, owner: str, repo: str, number: int, result: ReviewResult) -> dict:
        comments = [self._comment(item) for item in result.findings if item.location.side == "RIGHT"]
        response = httpx.post(
            f"{self.api_url}/repos/{owner}/{repo}/pulls/{number}/reviews",
            headers=self._headers(token),
            json={
                "commit_id": result.head_sha,
                "event": "COMMENT",
                "body": f"ProofReview published {len(comments)} verified finding(s).",
                "comments": comments,
            },
            timeout=30,
        )
        self._raise(response)
        return response.json()

    @staticmethod
    def _comment(finding: Finding) -> dict:
        body = (
            f"**[{finding.severity.value.upper()}] {finding.title}**\n\n{finding.claim}\n\n"
            f"**Failure scenario:** {finding.failure_scenario.trigger} → {finding.failure_scenario.observed_result}\n\n"
            f"**Suggested direction:** {finding.fix_direction}\n\n**Regression test:** {finding.regression_test}"
        )
        return {"path": finding.location.path, "line": finding.location.end_line, "side": "RIGHT", "body": body}

    @staticmethod
    def _headers(token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    @staticmethod
    def _raise(response: httpx.Response) -> None:
        if response.is_error:
            raise GitHubError(f"GitHub API returned {response.status_code}: {response.text[:500]}")
