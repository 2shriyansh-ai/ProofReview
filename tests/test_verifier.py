from proofreview.gitdiff import parse_unified_diff
from proofreview.providers import HeuristicProvider
from proofreview.verifier import verify_findings


def test_verifier_accepts_timeout_finding_on_changed_line():
    raw = """diff --git a/client.py b/client.py
--- a/client.py
+++ b/client.py
@@ -1 +1,2 @@
 import requests
+response = requests.get(url)
"""
    changed = parse_unified_diff(raw)
    candidates = HeuristicProvider().review(changed[0], [])
    verified, rejected = verify_findings(candidates, changed)
    assert len(verified) == 1
    assert not rejected
    assert verified[0].category.value == "reliability"


def test_clean_change_abstains():
    raw = """diff --git a/math_utils.py b/math_utils.py
--- a/math_utils.py
+++ b/math_utils.py
@@ -1 +1,2 @@
 def add(a, b):
+    return a + b
"""
    changed = parse_unified_diff(raw)
    candidates = HeuristicProvider().review(changed[0], [])
    verified, rejected = verify_findings(candidates, changed)
    assert verified == []
    assert rejected == []
