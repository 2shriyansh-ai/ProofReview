# ProofReview

ProofReview is an evidence-backed Python code reviewer. It compares two Git revisions, maps changed lines, gathers repository context, generates bounded candidate findings, challenges those candidates, and publishes only findings that meet explicit evidence thresholds.

**Interactive demo:** https://2shriyansh-ai.github.io/ProofReview/

**Engineering case study:** https://2shriyansh-ai.github.io/ProofReview/case-study.html

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
proofreview review --repo C:\path\to\repo --base HEAD~1 --head HEAD
pytest
```

Run the optional local API and dashboard:

```powershell
uvicorn proofreview.api:app --reload
```

Open `http://127.0.0.1:8000/`.

## What is implemented

- Strict Pydantic contracts for evidence, findings, coverage, metrics, and reviews
- Git revision validation and unified-diff parsing
- Correct new-side line mapping, including multiple hunks and renames
- Python-only scope and generated/binary/lockfile filtering
- AST-based enclosing-symbol context plus repository symbol/test search
- Four bounded deterministic candidate reviewers
- Adversarial verification, rejection reasons, deduplication, ranking, and abstention
- JSON and terminal reports with persisted run artifacts
- SQLite run/checkpoint store and idempotent review keys
- Benchmark manifest runner and aggregate metrics
- FastAPI review endpoint, run inspection, dashboard, and signed GitHub webhook boundary
- Typed OpenAI Responses API provider with structured output
- GitHub App JWT/installation authentication and PR/check publishing client
- Durable one-host job queue with bounded retry and backoff
- API-key protection, request IDs, security headers, and Docker test sandbox

The deterministic reviewers make the application runnable without paid credentials. The `ReviewProvider` protocol is the seam for adding a hosted or local LLM while preserving the same verifier and evidence rules.

## Honest limitations

- Python is the only reviewed language in v0.1.
- The built-in reviewers intentionally cover a small, high-signal rule set.
- GitHub publication requires App credentials and is not exercised by local tests.
- Static tools such as Semgrep, Ruff, and mypy are invoked only when installed.
- Benchmark quality depends on curated, non-leaking cases.

See [PHASES.md](PHASES.md) for delivery status.

Build and run the reproducible eight-case benchmark:

```powershell
python scripts/build_demo_benchmark.py
proofreview benchmark --manifest .proofreview/benchmark/manifest.json
```
