from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .models import ChangedFile, ChangedLine, DiffHunk

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
SKIP_PARTS = {"vendor", "vendors", "node_modules", ".venv", "dist", "build"}
SKIP_SUFFIXES = {".lock", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".ipynb", ".min.js"}


class GitError(RuntimeError):
    pass


def run_git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise GitError(result.stderr.strip() or "git command failed")
    return result.stdout


def validate_repository(repo: Path, base: str, head: str) -> tuple[str, str]:
    if not repo.exists():
        raise GitError(f"repository does not exist: {repo}")
    if run_git(repo, "rev-parse", "--is-inside-work-tree").strip() != "true":
        raise GitError(f"not a Git repository: {repo}")
    base_sha = run_git(repo, "rev-parse", "--verify", f"{base}^{{commit}}").strip()
    head_sha = run_git(repo, "rev-parse", "--verify", f"{head}^{{commit}}").strip()
    return base_sha, head_sha


def should_skip(path: str) -> str | None:
    normalized = path.replace("\\", "/")
    parts = set(normalized.split("/"))
    if parts & SKIP_PARTS:
        return "generated_or_vendored"
    if any(normalized.endswith(suffix) for suffix in SKIP_SUFFIXES):
        return "binary_generated_or_lockfile"
    if not normalized.endswith(".py"):
        return "unsupported_language"
    return None


def get_diff(repo: Path, base_sha: str, head_sha: str) -> list[ChangedFile]:
    raw = run_git(
        repo,
        "diff",
        "--find-renames",
        "--no-ext-diff",
        "--unified=3",
        "--no-color",
        base_sha,
        head_sha,
        "--",
    )
    return parse_unified_diff(raw)


def parse_unified_diff(raw: str) -> list[ChangedFile]:
    files: list[ChangedFile] = []
    current: ChangedFile | None = None
    current_hunk: DiffHunk | None = None
    old_cursor = new_cursor = 0

    for raw_line in raw.splitlines():
        if raw_line.startswith("diff --git "):
            if current is not None:
                current.skipped_reason = should_skip(current.path)
                files.append(current)
            parts = raw_line.split(" ", 3)
            old_path = parts[2][2:] if len(parts) > 2 else None
            new_path = parts[3][2:] if len(parts) > 3 else None
            current = ChangedFile(old_path=old_path, new_path=new_path, status="modified")
            current_hunk = None
            continue
        if current is None:
            continue
        if raw_line.startswith("new file mode"):
            current.status = "added"
        elif raw_line.startswith("deleted file mode"):
            current.status = "deleted"
        elif raw_line.startswith("rename from "):
            current.status = "renamed"
            current.old_path = raw_line[len("rename from "):]
        elif raw_line.startswith("rename to "):
            current.status = "renamed"
            current.new_path = raw_line[len("rename to "):]
        elif raw_line.startswith("--- "):
            value = raw_line[4:]
            current.old_path = None if value == "/dev/null" else value.removeprefix("a/")
        elif raw_line.startswith("+++ "):
            value = raw_line[4:]
            current.new_path = None if value == "/dev/null" else value.removeprefix("b/")
        elif match := HUNK_RE.match(raw_line):
            old_start = int(match.group(1))
            old_count = int(match.group(2) or 1)
            new_start = int(match.group(3))
            new_count = int(match.group(4) or 1)
            current_hunk = DiffHunk(
                old_start=old_start,
                old_count=old_count,
                new_start=new_start,
                new_count=new_count,
                lines=[],
            )
            current.hunks.append(current_hunk)
            old_cursor, new_cursor = old_start, new_start
        elif current_hunk is not None and raw_line and raw_line[0] in " +-":
            prefix, content = raw_line[0], raw_line[1:]
            if prefix == "+":
                current_hunk.lines.append(ChangedLine(old_line=None, new_line=new_cursor, content=content, kind="add"))
                new_cursor += 1
            elif prefix == "-":
                current_hunk.lines.append(ChangedLine(old_line=old_cursor, new_line=None, content=content, kind="delete"))
                old_cursor += 1
            else:
                current_hunk.lines.append(ChangedLine(old_line=old_cursor, new_line=new_cursor, content=content, kind="context"))
                old_cursor += 1
                new_cursor += 1

    if current is not None:
        current.skipped_reason = should_skip(current.path)
        files.append(current)
    return files


def file_at_revision(repo: Path, revision: str, path: str) -> str:
    return run_git(repo, "show", f"{revision}:{path}")
