import pytest
from pydantic import ValidationError

from proofreview.models import Evidence, Finding, FindingStatus, Verification


def test_evidence_rejects_reversed_lines():
    with pytest.raises(ValidationError):
        Evidence(path="a.py", start_line=4, end_line=2, kind="changed_code", reason="invalid order")


def test_rejected_finding_requires_reason():
    data = {
        "id": "f1", "category": "correctness", "severity": "medium", "confidence": 0.9,
        "title": "Incorrect boundary behavior", "claim": "Boundary input fails",
        "failure_scenario": {"preconditions": ["boundary input"], "trigger": "call function", "observed_result": "fails", "expected_result": "works"},
        "location": {"path": "a.py", "start_line": 2, "end_line": 2},
        "evidence": [], "fix_direction": "include the boundary", "regression_test": "test boundary",
        "verification": Verification(status=FindingStatus.REJECTED),
    }
    with pytest.raises(ValidationError):
        Finding.model_validate(data)
