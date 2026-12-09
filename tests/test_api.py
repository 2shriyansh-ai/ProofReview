import hashlib
import hmac

from fastapi.testclient import TestClient

from proofreview.api import app


def test_health():
    assert TestClient(app).get("/health/live").json() == {"status": "ok"}


def test_webhook_rejects_bad_signature(monkeypatch):
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "secret")
    response = TestClient(app).post("/webhooks/github", content=b"{}", headers={"X-Hub-Signature-256": "sha256=bad"})
    assert response.status_code == 401


def test_api_key_is_enforced_when_configured(monkeypatch):
    monkeypatch.setenv("PROOFREVIEW_API_KEY", "service-secret")
    response = TestClient(app).get("/api/runs")
    assert response.status_code == 401
    accepted = TestClient(app).get("/api/runs", headers={"X-API-Key": "service-secret"})
    assert accepted.status_code == 200
