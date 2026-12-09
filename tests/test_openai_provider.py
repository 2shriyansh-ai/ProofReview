from types import SimpleNamespace

from proofreview.gitdiff import parse_unified_diff
from proofreview.models import CandidateBatch
from proofreview.providers import OpenAIProvider


def test_openai_provider_uses_typed_parse(monkeypatch):
    recorded = {}

    class Responses:
        def parse(self, **kwargs):
            recorded.update(kwargs)
            return SimpleNamespace(output_parsed=CandidateBatch(findings=[]))

    class FakeOpenAI:
        def __init__(self, api_key):
            recorded["api_key"] = api_key
            self.responses = Responses()

    monkeypatch.setattr("openai.OpenAI", FakeOpenAI)
    changed = parse_unified_diff("""diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1 +1 @@
-value = 1
+value = 2
""")[0]
    provider = OpenAIProvider(model="test-model", api_key="test-key")
    assert provider.review(changed, []) == []
    assert recorded["model"] == "test-model"
    assert recorded["text_format"] is CandidateBatch
    assert "untrusted data" in recorded["instructions"]
