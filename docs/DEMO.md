# Interview demo

## Local review

```powershell
cd proofreview
.\.venv\Scripts\Activate.ps1
proofreview review --repo C:\path\to\python-repo --base HEAD~1 --head HEAD
```

Show the reviewer returning a precise finding for a newly added request without a timeout, then show:

- exact head SHA and changed line;
- concrete failure scenario;
- fix and regression-test direction;
- persisted JSON artifact under `.proofreview/runs`;
- rejected candidates and rejection reasons;
- explicit abstention on a clean change.

## Dashboard

```powershell
uvicorn proofreview.api:app --reload
```

Open `http://127.0.0.1:8000/` and use `POST /api/reviews` through the OpenAPI interface at `/docs`.

## Reproducible benchmark

```powershell
python scripts/build_demo_benchmark.py
proofreview benchmark --manifest .proofreview/benchmark/manifest.json
```

The demo corpus contains four planted defects and four clean controls. It verifies the complete benchmark machinery; it is not a replacement for the curated historical corpus used for research claims.

## Interview explanation

> Candidate generators optimize for finding possible defects. ProofReview then applies deterministic line validation and an independent publication policy. The important output is not merely a comment; it is the audit trail showing why the claim was accepted or suppressed.
