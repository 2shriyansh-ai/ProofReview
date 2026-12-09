import httpx

from proofreview.github import GitHubAppClient
from proofreview.models import (
    Category, FailureScenario, Finding, Location, Severity
)


def finding():
    return Finding(
        id="f1", category=Category.RELIABILITY, severity=Severity.MEDIUM, confidence=0.95,
        title="Request can block", claim="No timeout is set",
        failure_scenario=FailureScenario(
            preconditions=["peer stalls"], trigger="send request", observed_result="worker blocks", expected_result="timeout",
        ),
        location=Location(path="client.py", start_line=2, end_line=2), evidence=[],
        fix_direction="set timeout", regression_test="mock stalled peer",
    )


def test_github_comment_contains_actionable_fields():
    comment = GitHubAppClient._comment(finding())
    assert comment["path"] == "client.py"
    assert comment["line"] == 2
    assert "Failure scenario" in comment["body"]
    assert "Regression test" in comment["body"]
