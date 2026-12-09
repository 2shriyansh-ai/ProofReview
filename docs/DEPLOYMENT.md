# Deployment and activation

## Local production-like run

```powershell
Copy-Item .env.example .env
# Replace secrets in .env
docker compose up --build
```

The API listens on port 8000 and the worker claims durable SQLite jobs. For a multi-host deployment, replace SQLite jobs and the run store with a managed database and queue.

## OpenAI semantic review

Set `OPENAI_API_KEY`, then run:

```powershell
proofreview review --repo C:\repo --base HEAD~1 --head HEAD --provider hybrid
```

The provider uses the Responses API with Pydantic structured output. Candidate output is still checked by the deterministic verifier.

## GitHub App

Create a GitHub App with these minimum repository permissions:

- Contents: read
- Metadata: read
- Pull requests: read and write
- Checks: read and write

Subscribe to pull-request events and set the webhook URL to `/webhooks/github`. Configure:

```text
GITHUB_WEBHOOK_SECRET
GITHUB_APP_ID
GITHUB_PRIVATE_KEY_PATH
```

The code validates webhook signatures, creates installation tokens, fetches PR metadata, publishes a Check Run, and posts one batched PR review. Live activation still requires installing the App on a repository.

## Security notes

- Rotate API and webhook secrets.
- Terminate TLS at a trusted proxy.
- Restrict repository mounts to the worker.
- Do not mount a Docker socket into the public API container.
- Run untrusted repository tests only through the network-disabled sandbox helper.
- Replace the single service API key with OIDC or tenant-aware authentication before multi-user use.
