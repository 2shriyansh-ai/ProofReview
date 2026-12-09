from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field

from .models import Category
from .pipeline import ReviewPipeline


class BenchmarkCase(BaseModel):
    id: str
    repository: Path
    base: str
    head: str
    expected_finding: bool
    expected_category: Category | None = None
    expected_path: str | None = None


class BenchmarkReport(BaseModel):
    cases: int
    true_positives: int
    false_positives: int
    true_negatives: int
    false_negatives: int
    precision: float
    recall: float
    abstention_rate_on_clean: float
    details: list[dict] = Field(default_factory=list)


def run_benchmark(manifest: Path, pipeline: ReviewPipeline | None = None) -> BenchmarkReport:
    pipeline = pipeline or ReviewPipeline()
    raw = json.loads(manifest.read_text(encoding="utf-8"))
    cases = [BenchmarkCase.model_validate(item) for item in raw]
    tp = fp = tn = fn = 0
    details = []
    for case in cases:
        result = pipeline.review(case.repository, case.base, case.head)
        matches = [
            finding for finding in result.findings
            if (case.expected_category is None or finding.category == case.expected_category)
            and (case.expected_path is None or finding.location.path == case.expected_path)
        ]
        predicted = bool(matches)
        if case.expected_finding and predicted:
            tp += 1
        elif case.expected_finding:
            fn += 1
        elif predicted:
            fp += 1
        else:
            tn += 1
        details.append({"id": case.id, "expected": case.expected_finding, "predicted": predicted})
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    clean = tn + fp
    return BenchmarkReport(
        cases=len(cases), true_positives=tp, false_positives=fp, true_negatives=tn,
        false_negatives=fn, precision=precision, recall=recall,
        abstention_rate_on_clean=tn / clean if clean else 1.0, details=details,
    )
