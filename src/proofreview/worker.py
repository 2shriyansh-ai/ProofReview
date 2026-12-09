from __future__ import annotations

import argparse
import time
from pathlib import Path

from .jobs import JobQueue
from .pipeline import ReviewPipeline
from .store import RunStore


def run_worker(data_dir: Path, once: bool = False) -> None:
    queue = JobQueue(data_dir / "jobs.db")
    pipeline = ReviewPipeline(store=RunStore(data_dir / "service.db"))
    while True:
        job = queue.claim()
        if job is None:
            if once:
                return
            time.sleep(1)
            continue
        try:
            pipeline.review(Path(job.repository), job.base, job.head)
            queue.complete(job.id)
        except Exception as exc:
            queue.fail(job, repr(exc))
        if once:
            return


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path(".proofreview"))
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    run_worker(args.data_dir, args.once)


if __name__ == "__main__":
    main()
