from __future__ import annotations

import hashlib
import json
import time
import uuid
from pathlib import Path

from .context import changed_context
from .gitdiff import get_diff, validate_repository
from .models import Coverage, ReviewConfig, ReviewMetrics, ReviewResult
from .providers import HeuristicProvider, HybridProvider, OpenAIProvider, ReviewProvider
from .store import RunStore
from .verifier import verify_findings


class ReviewPipeline:
    def __init__(self, provider: ReviewProvider | None = None, store: RunStore | None = None):
        self.provider = provider or HeuristicProvider()
        self.store = store

    def review(self, repo: Path, base: str, head: str, config: ReviewConfig | None = None) -> ReviewResult:
        started = time.perf_counter()
        config = config or ReviewConfig()
        if isinstance(self.provider, HeuristicProvider) and config.provider != "heuristic":
            self.provider = OpenAIProvider(config.model) if config.provider == "openai" else HybridProvider(config.model)
        repo = repo.resolve()
        base_sha, head_sha = validate_repository(repo, base, head)
        review_key = hashlib.sha256(f"{repo}:{base_sha}:{head_sha}:{self.provider.name}".encode()).hexdigest()
        if self.store and (cached := self.store.get(review_key)):
            return cached
        if self.store:
            self.store.checkpoint(review_key, "fetching", "running")

        changed_files = get_diff(repo, base_sha, head_sha)
        reviewed = [item for item in changed_files if not item.skipped_reason and item.new_path]
        skipped = {item.path: item.skipped_reason for item in changed_files if item.skipped_reason}
        partial = False
        if len(reviewed) > config.maximum_files:
            for item in reviewed[config.maximum_files:]:
                skipped[item.path] = "maximum_files_budget"
            reviewed = reviewed[:config.maximum_files]
            partial = True
        total_lines = sum(len(item.commentable_lines) for item in reviewed)
        if total_lines > config.maximum_changed_lines:
            allowed = []
            used = 0
            for item in reviewed:
                count = len(item.commentable_lines)
                if used + count > config.maximum_changed_lines:
                    skipped[item.path] = "maximum_changed_lines_budget"
                    partial = True
                    continue
                allowed.append(item)
                used += count
            reviewed = allowed
            total_lines = used
        if self.store:
            self.store.checkpoint(review_key, "normalizing", "completed", {"files": len(changed_files)})

        candidates = []
        for item in reviewed:
            context = changed_context(repo, head_sha, item)
            candidates.extend(self.provider.review(item, context))
        if self.store:
            self.store.checkpoint(review_key, "analyzing", "completed", {"candidates": len(candidates)})
        verified, rejected = verify_findings(candidates, reviewed, config.maximum_findings)
        if self.store:
            self.store.checkpoint(review_key, "verifying", "completed", {"verified": len(verified), "rejected": len(rejected)})

        duration = int((time.perf_counter() - started) * 1000)
        result = ReviewResult(
            review_id=str(uuid.uuid4()), repository=str(repo), base_sha=base_sha, head_sha=head_sha,
            status="partial" if partial or skipped else "completed",
            coverage=Coverage(
                changed_files=len(changed_files), reviewed_files=len(reviewed), skipped_files=skipped,
                changed_lines=total_lines,
            ),
            findings=verified, rejected_findings=rejected,
            metrics=ReviewMetrics(
                duration_ms=duration, candidate_count=len(candidates), verified_count=len(verified),
                rejected_count=len(rejected), estimated_cost_usd=0.0,
            ),
            warnings=["Review coverage is partial"] if partial or skipped else [],
        )
        artifact_dir = repo / config.artifact_directory
        artifact_dir.mkdir(parents=True, exist_ok=True)
        (artifact_dir / f"{result.review_id}.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
        if self.store:
            self.store.save(review_key, result)
        return result
