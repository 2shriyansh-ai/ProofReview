# Architecture

```text
CLI / REST / GitHub webhook
             |
       ReviewPipeline
       /     |      \
 Git diff  context  provider
                     |
                 candidates
                     |
                  verifier
                 /        \
            published    rejected audit
                 \        /
              JSON artifacts + SQLite checkpoints
```

The system is a modular monolith. The review engine has no dependency on GitHub and accepts immutable base/head revisions. Delivery adapters translate local CLI, REST, or pull-request events into that contract.

## Trust boundaries

- Repository contents are untrusted input.
- Git subprocess calls use argument arrays and never interpolate a shell command.
- Webhooks require HMAC-SHA256 verification.
- Findings cannot bypass deterministic location and threshold checks.
- Partial coverage is represented explicitly.
- Review identity includes repository, revisions, and provider version.

## Extension points

- Implement `ReviewProvider` to add a hosted or local LLM.
- Add deterministic analyzers through `tools.py`.
- Add new delivery adapters without changing `ReviewPipeline`.
- Replace SQLite with a service database/queue while retaining review keys and stages.
