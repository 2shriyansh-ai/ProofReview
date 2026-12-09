from __future__ import annotations

import hashlib
import hmac
import logging
import os
import time
import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .pipeline import ReviewPipeline
from .jobs import JobQueue
from .store import RunStore

DATA_DIR = Path(os.getenv("PROOFREVIEW_DATA_DIR", ".proofreview"))
STORE = RunStore(DATA_DIR / "service.db")
PIPELINE = ReviewPipeline(store=STORE)
QUEUE = JobQueue(DATA_DIR / "jobs.db")
app = FastAPI(title="ProofReview", version="0.1.0")
logger = logging.getLogger("proofreview.api")


class ReviewRequest(BaseModel):
    repository: Path
    base: str
    head: str


def require_service_key(x_api_key: str | None = Header(default=None)) -> None:
    configured = os.getenv("PROOFREVIEW_API_KEY")
    if configured and (not x_api_key or not hmac.compare_digest(configured, x_api_key)):
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.middleware("http")
async def request_observability(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    logger.info("request", extra={
        "request_id": request_id, "method": request.method, "path": request.url.path,
        "status": response.status_code, "duration_ms": int((time.perf_counter() - started) * 1000),
    })
    return response


@app.get("/health/live")
def live() -> dict:
    return {"status": "ok"}


@app.post("/api/reviews", dependencies=[Depends(require_service_key)])
def create_review(request: ReviewRequest):
    try:
        return PIPELINE.review(request.repository, request.base, request.head)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/jobs", status_code=202, dependencies=[Depends(require_service_key)])
def create_job(request: ReviewRequest) -> dict:
    job_id = QUEUE.enqueue(str(request.repository), request.base, request.head)
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/jobs/{job_id}", dependencies=[Depends(require_service_key)])
def get_job(job_id: str) -> dict:
    status = QUEUE.status(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return status


@app.get("/api/runs", dependencies=[Depends(require_service_key)])
def runs() -> list[dict]:
    return STORE.list_runs()


@app.post("/webhooks/github", status_code=202)
async def github_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_delivery: str | None = Header(default=None),
):
    body = await request.body()
    secret = os.getenv("GITHUB_WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(status_code=503, detail="GitHub webhook is not configured")
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not x_hub_signature_256 or not hmac.compare_digest(expected, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    payload = await request.json()
    STORE.checkpoint(x_github_delivery or expected, "webhook", "accepted", {
        "action": payload.get("action"),
        "repository": payload.get("repository", {}).get("full_name"),
    })
    return {"accepted": True, "delivery": x_github_delivery}


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    rows = "".join(
        f"<tr><td>{item['review_key'][:12]}</td><td>{item['status']}</td><td>{item['updated_at']}</td></tr>"
        for item in STORE.list_runs()
    ) or "<tr><td colspan='3'>No reviews yet</td></tr>"
    return f"""<!doctype html><html><head><title>ProofReview</title><style>
    body{{font-family:system-ui;max-width:960px;margin:48px auto;padding:0 20px;background:#0b1020;color:#e8edf7}}
    h1{{color:#7dd3fc}} .card{{background:#151c31;padding:24px;border-radius:14px}}
    table{{width:100%;border-collapse:collapse}}td,th{{padding:12px;text-align:left;border-bottom:1px solid #2b3655}}
    code{{color:#a7f3d0}}
    </style></head><body><h1>ProofReview</h1><p>Evidence-backed code review with explicit abstention.</p>
    <div class='card'><h2>Recent review runs</h2><table><thead><tr><th>Key</th><th>Status</th><th>Updated</th></tr></thead>
    <tbody>{rows}</tbody></table></div><p>POST a local review to <code>/api/reviews</code>.</p></body></html>"""
