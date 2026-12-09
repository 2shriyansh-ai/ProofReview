import pytest

from proofreview.gitdiff import parse_unified_diff
from proofreview.providers import HeuristicProvider
from proofreview.verifier import verify_findings


CASES = [
    ("shell", "result = subprocess.run(command, shell=True)", "security"),
    ("eval", "result = eval(user_expression)", "security"),
    ("sql", "cursor.execute(f\"SELECT * FROM users WHERE id={user_id}\")", "security"),
    ("timeout", "response = requests.get(url)", "reliability"),
    ("broad-except", "except Exception:", "reliability"),
]


@pytest.mark.parametrize("name,line,category", CASES)
def test_bug_fixtures(name, line, category):
    raw = f"""diff --git a/case.py b/case.py
--- a/case.py
+++ b/case.py
@@ -1 +1,2 @@
 value = 1
+{line}
"""
    changed = parse_unified_diff(raw)
    candidates = HeuristicProvider().review(changed[0], [])
    verified, _ = verify_findings(candidates, changed)
    assert verified, name
    assert verified[0].category.value == category


@pytest.mark.parametrize("line", [
    "value = left + right",
    "response = requests.get(url, timeout=5)",
    "items = [item for item in values if item.active]",
])
def test_abstention_fixtures(line):
    raw = f"""diff --git a/clean.py b/clean.py
--- a/clean.py
+++ b/clean.py
@@ -1 +1,2 @@
 value = 1
+{line}
"""
    changed = parse_unified_diff(raw)
    candidates = HeuristicProvider().review(changed[0], [])
    verified, _ = verify_findings(candidates, changed)
    assert verified == []
