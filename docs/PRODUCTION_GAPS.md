# Production gaps

The repository provides a complete local MVP and integration boundaries. The following require external systems, credentials, data, or extended validation before a production claim is justified:

1. **Model evaluation** — the OpenAI structured-output provider is implemented; live quality/cost evaluation requires an API key and benchmark corpus.
2. **Historical corpus** — curate bug-introducing commits, clean controls, licenses, and non-leaking ground truth.
3. **Live GitHub activation** — App authentication and publishing are implemented; a registered and installed GitHub App is required to exercise them live.
4. **Multi-host work queue** — the durable SQLite queue supports one host; use a managed queue/database for horizontal scaling.
5. **Sandbox operations** — a disposable network-disabled Docker runner is implemented; production needs pinned images and host-level hardening.
6. **Security review** — secret management, tenant isolation, retention, audit logging, dependency scanning, and penetration testing.
7. **Operations** — production database, backups, alerting, tracing, rate limits, SLOs, and incident procedures.
8. **Calibration** — thresholds in v0.1 are policies, not statistically calibrated probabilities.

These are not hidden behind a “100% complete” label because account activation, dataset quality, and production certification cannot be validated by repository code alone.
