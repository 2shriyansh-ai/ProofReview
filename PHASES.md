# Delivery status

| Phase | Status | Notes |
|---|---|---|
| 0. Contracts | Complete | Typed models, policies, and tests |
| 1. Git diff engine | Complete | Revisions, hunks, line maps, filtering |
| 2. Basic reviewer | Complete for activation | Offline provider plus typed OpenAI Responses API provider |
| 3. Context retrieval | Complete for Python MVP | AST symbol context, definitions/usages/tests |
| 4. Verification | Complete for MVP | Location, evidence, scenario, thresholds, rejection audit |
| 5. Specialized reviewers | Complete as contracts and provider prompts | Semantic provider covers all four categories; offline fallback is intentionally narrower |
| 6. Deterministic tools | Complete as adapters | Ruff, mypy, Semgrep JSON adapters when installed |
| 7. Benchmarking | Framework and demo corpus complete | Eight-case reproducible corpus passes; historical corpus requires human curation |
| 8. Durable execution | Complete for one-host deployment | SQLite queue, retry/backoff, checkpoints, idempotency, persisted artifacts |
| 9. GitHub App | Code complete, activation pending | Signed webhooks, App JWT, installation token, Check Run and PR review publishing |
| 10. Dashboard | Complete as local MVP | FastAPI HTML dashboard and run API |

“Complete” means the scoped local MVP capability is implemented and tested. It does not mean production certification, support for all languages, a calibrated model, or a deployed GitHub Marketplace product.
