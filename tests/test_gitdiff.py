from proofreview.gitdiff import parse_unified_diff


DIFF = """diff --git a/app.py b/app.py
index 1111111..2222222 100644
--- a/app.py
+++ b/app.py
@@ -1,3 +1,4 @@
 def value():
-    return 1
+    number = 2
+    return number

"""


def test_parse_diff_maps_new_lines():
    files = parse_unified_diff(DIFF)
    assert len(files) == 1
    assert files[0].path == "app.py"
    assert files[0].commentable_lines == {2, 3}
    assert files[0].status == "modified"


def test_non_python_is_skipped():
    raw = """diff --git a/readme.md b/readme.md
--- a/readme.md
+++ b/readme.md
@@ -1 +1 @@
-old
+new
"""
    assert parse_unified_diff(raw)[0].skipped_reason == "unsupported_language"
