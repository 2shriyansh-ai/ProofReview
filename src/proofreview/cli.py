from __future__ import annotations

import argparse
import json
from pathlib import Path

from .benchmark import run_benchmark
from .models import ReviewConfig
from .pipeline import ReviewPipeline
from .reporting import terminal_report
from .store import RunStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="proofreview", description="Evidence-backed code reviewer")
    sub = parser.add_subparsers(dest="command", required=True)
    review = sub.add_parser("review", help="Review two Git revisions")
    review.add_argument("--repo", type=Path, required=True)
    review.add_argument("--base", required=True)
    review.add_argument("--head", required=True)
    review.add_argument("--format", choices=("text", "json"), default="text")
    review.add_argument("--max-findings", type=int, default=5)
    review.add_argument("--provider", choices=("heuristic", "openai", "hybrid"), default="heuristic")
    review.add_argument("--model", default="gpt-6.2-astra")
    benchmark = sub.add_parser("benchmark", help="Run a benchmark manifest")
    benchmark.add_argument("--manifest", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "benchmark":
        report = run_benchmark(args.manifest)
        print(report.model_dump_json(indent=2))
        return 0
    db = args.repo.resolve() / ".proofreview" / "runs.db"
    result = ReviewPipeline(store=RunStore(db)).review(
        args.repo, args.base, args.head, ReviewConfig(
            maximum_findings=args.max_findings, provider=args.provider, model=args.model
        )
    )
    print(result.model_dump_json(indent=2) if args.format == "json" else terminal_report(result))
    return 1 if result.findings else (3 if result.status == "partial" else 0)


if __name__ == "__main__":
    raise SystemExit(main())
