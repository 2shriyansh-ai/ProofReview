from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Category(StrEnum):
    CORRECTNESS = "correctness"
    SECURITY = "security"
    RELIABILITY = "reliability"
    TESTS = "tests"


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class FindingStatus(StrEnum):
    CANDIDATE = "candidate"
    VERIFIED = "verified"
    REJECTED = "rejected"
    PUBLISHED = "published"


class RejectionReason(StrEnum):
    INVALID_LOCATION = "invalid_location"
    UNCHANGED_AND_UNAFFECTED = "unchanged_and_unaffected"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    NO_FAILURE_SCENARIO = "no_failure_scenario"
    EXISTING_GUARD = "existing_guard"
    CONTRADICTED_BY_TESTS = "contradicted_by_tests"
    DETERMINISTIC_TOOL_DUPLICATE = "deterministic_tool_duplicate"
    DUPLICATE = "duplicate"
    LOW_IMPACT = "low_impact"
    LOW_CONFIDENCE = "low_confidence"
    BUDGET_EXCEEDED = "budget_exceeded"
    PROMPT_INJECTION = "prompt_injection"
    OUT_OF_SCOPE = "out_of_scope"


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    kind: Literal["changed_code", "repository_context", "test", "tool"]
    reason: str = Field(min_length=3)
    excerpt: str | None = None

    @model_validator(mode="after")
    def validate_lines(self) -> "Evidence":
        if self.end_line < self.start_line:
            raise ValueError("end_line cannot precede start_line")
        return self


class FailureScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    preconditions: list[str] = Field(min_length=1)
    trigger: str = Field(min_length=3)
    observed_result: str = Field(min_length=3)
    expected_result: str = Field(min_length=3)


class Location(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    side: Literal["RIGHT", "LEFT", "SUMMARY"] = "RIGHT"

    @model_validator(mode="after")
    def validate_lines(self) -> "Location":
        if self.end_line < self.start_line:
            raise ValueError("end_line cannot precede start_line")
        return self


class Verification(BaseModel):
    status: FindingStatus = FindingStatus.CANDIDATE
    verifier: str = "proofreview-verifier-v1"
    reason: str = "Pending verification"
    rejection_reason: RejectionReason | None = None


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    category: Category
    severity: Severity
    confidence: float = Field(ge=0, le=1)
    title: str = Field(min_length=3, max_length=120)
    claim: str = Field(min_length=3)
    failure_scenario: FailureScenario
    location: Location
    evidence: list[Evidence]
    contradictions_checked: list[str] = Field(default_factory=list)
    fix_direction: str = Field(min_length=3)
    regression_test: str = Field(min_length=3)
    verification: Verification = Field(default_factory=Verification)

    @model_validator(mode="after")
    def validate_lifecycle(self) -> "Finding":
        if self.verification.status in {FindingStatus.VERIFIED, FindingStatus.PUBLISHED}:
            if not self.evidence:
                raise ValueError("verified findings require evidence")
            if self.verification.rejection_reason is not None:
                raise ValueError("verified findings cannot have a rejection reason")
        if self.verification.status == FindingStatus.REJECTED and self.verification.rejection_reason is None:
            raise ValueError("rejected findings require a rejection reason")
        return self


class CandidateBatch(BaseModel):
    """Structured model output. The deterministic verifier remains authoritative."""
    findings: list[Finding] = Field(default_factory=list, max_length=20)


class ChangedLine(BaseModel):
    old_line: int | None
    new_line: int | None
    content: str
    kind: Literal["add", "delete", "context"]


class DiffHunk(BaseModel):
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[ChangedLine]


class ChangedFile(BaseModel):
    old_path: str | None
    new_path: str | None
    status: Literal["added", "modified", "deleted", "renamed"]
    hunks: list[DiffHunk] = Field(default_factory=list)
    skipped_reason: str | None = None

    @property
    def path(self) -> str:
        return self.new_path or self.old_path or "unknown"

    @property
    def commentable_lines(self) -> set[int]:
        return {
            line.new_line
            for hunk in self.hunks
            for line in hunk.lines
            if line.kind == "add" and line.new_line is not None
        }


class ReviewConfig(BaseModel):
    maximum_findings: int = Field(default=5, ge=1, le=20)
    maximum_files: int = Field(default=20, ge=1)
    maximum_changed_lines: int = Field(default=1500, ge=1)
    minimum_severity: Severity = Severity.MEDIUM
    artifact_directory: Path = Path(".proofreview/runs")
    provider: Literal["heuristic", "openai", "hybrid"] = "heuristic"
    model: str = "gpt-6.2-astra"


class Coverage(BaseModel):
    changed_files: int = 0
    reviewed_files: int = 0
    skipped_files: dict[str, str] = Field(default_factory=dict)
    changed_lines: int = 0


class ReviewMetrics(BaseModel):
    duration_ms: int = 0
    candidate_count: int = 0
    verified_count: int = 0
    rejected_count: int = 0
    estimated_cost_usd: float = 0.0


class ReviewResult(BaseModel):
    review_id: str
    repository: str
    base_sha: str
    head_sha: str
    status: Literal["completed", "partial", "failed"]
    coverage: Coverage
    findings: list[Finding]
    rejected_findings: list[Finding]
    metrics: ReviewMetrics
    warnings: list[str] = Field(default_factory=list)
