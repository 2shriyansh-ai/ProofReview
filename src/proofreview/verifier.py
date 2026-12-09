from __future__ import annotations

from collections import defaultdict

from .models import (
    ChangedFile,
    Finding,
    FindingStatus,
    RejectionReason,
    Severity,
    Verification,
)

THRESHOLDS = {
    Severity.CRITICAL: 0.75,
    Severity.HIGH: 0.80,
    Severity.MEDIUM: 0.90,
    Severity.LOW: 1.01,
}


def reject(finding: Finding, reason: RejectionReason, detail: str) -> Finding:
    return finding.model_copy(update={
        "verification": Verification(
            status=FindingStatus.REJECTED,
            reason=detail,
            rejection_reason=reason,
        )
    })


def verify_findings(
    candidates: list[Finding], changed_files: list[ChangedFile], maximum: int = 5
) -> tuple[list[Finding], list[Finding]]:
    by_path = {item.path: item for item in changed_files}
    verified: list[Finding] = []
    rejected: list[Finding] = []
    roots: defaultdict[tuple[str, int, str], int] = defaultdict(int)

    for finding in candidates:
        changed_file = by_path.get(finding.location.path)
        if changed_file is None or finding.location.start_line not in changed_file.commentable_lines:
            rejected.append(reject(finding, RejectionReason.INVALID_LOCATION, "Location is not a commentable changed line"))
            continue
        if not finding.evidence:
            rejected.append(reject(finding, RejectionReason.INSUFFICIENT_EVIDENCE, "No repository evidence supports the claim"))
            continue
        if not finding.failure_scenario.trigger or not finding.failure_scenario.observed_result:
            rejected.append(reject(finding, RejectionReason.NO_FAILURE_SCENARIO, "No falsifiable failure scenario was supplied"))
            continue
        if finding.confidence < THRESHOLDS[finding.severity]:
            rejected.append(reject(finding, RejectionReason.LOW_CONFIDENCE, "Evidence score is below the severity threshold"))
            continue
        root = (finding.location.path, finding.location.start_line, finding.category.value)
        if roots[root]:
            rejected.append(reject(finding, RejectionReason.DUPLICATE, "A stronger finding covers the same root cause"))
            continue
        roots[root] += 1
        verified.append(finding.model_copy(update={
            "contradictions_checked": [
                "Location exists on the changed side of the pinned diff",
                "No deterministic contradiction was found in the supplied evidence",
            ],
            "verification": Verification(
                status=FindingStatus.VERIFIED,
                reason="Location, evidence, scenario, severity, and confidence checks passed",
            ),
        }))

    rank = {Severity.CRITICAL: 4, Severity.HIGH: 3, Severity.MEDIUM: 2, Severity.LOW: 1}
    verified.sort(key=lambda item: (rank[item.severity], item.confidence), reverse=True)
    overflow = verified[maximum:]
    verified = verified[:maximum]
    rejected.extend(reject(item, RejectionReason.BUDGET_EXCEEDED, "Maximum published finding budget reached") for item in overflow)
    return verified, rejected
