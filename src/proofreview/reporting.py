from __future__ import annotations

from .models import ReviewResult


def terminal_report(result: ReviewResult) -> str:
    lines = [
        f"ProofReview {result.status.upper()} — {result.base_sha[:8]}..{result.head_sha[:8]}",
        f"Coverage: {result.coverage.reviewed_files}/{result.coverage.changed_files} files, {result.coverage.changed_lines} changed lines",
        f"Findings: {len(result.findings)} verified, {len(result.rejected_findings)} rejected",
    ]
    for finding in result.findings:
        lines.extend([
            "",
            f"[{finding.severity.value.upper()}] {finding.title}",
            f"  {finding.location.path}:{finding.location.start_line}",
            f"  {finding.claim}",
            f"  Fix: {finding.fix_direction}",
            f"  Test: {finding.regression_test}",
        ])
    if not result.findings:
        lines.extend(["", "No publishable findings. The reviewer abstained."])
    if result.coverage.skipped_files:
        lines.extend(["", "Skipped:"])
        lines.extend(f"  {path}: {reason}" for path, reason in result.coverage.skipped_files.items())
    return "\n".join(lines)
