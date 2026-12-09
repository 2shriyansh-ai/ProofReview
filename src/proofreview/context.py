from __future__ import annotations

import ast
import re
from pathlib import Path

from .gitdiff import file_at_revision, run_git
from .models import ChangedFile, Evidence


def enclosing_symbol(source: str, line_number: int) -> tuple[int, int, str] | None:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    matches: list[tuple[int, int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            end = getattr(node, "end_lineno", node.lineno)
            if node.lineno <= line_number <= end:
                matches.append((node.lineno, end, node.name))
    return min(matches, key=lambda item: item[1] - item[0]) if matches else None


def changed_context(repo: Path, head_sha: str, changed_file: ChangedFile) -> list[Evidence]:
    if changed_file.new_path is None or changed_file.skipped_reason:
        return []
    try:
        source = file_at_revision(repo, head_sha, changed_file.new_path)
    except Exception:
        return []
    lines = source.splitlines()
    evidence: list[Evidence] = []
    seen: set[tuple[int, int]] = set()
    for changed_line in sorted(changed_file.commentable_lines):
        symbol = enclosing_symbol(source, changed_line)
        if symbol:
            start, end, name = symbol
        else:
            start, end, name = max(1, changed_line - 3), min(len(lines), changed_line + 3), "nearby code"
        key = (start, end)
        if key in seen:
            continue
        seen.add(key)
        evidence.append(Evidence(
            path=changed_file.new_path,
            start_line=start,
            end_line=end,
            kind="repository_context",
            reason=f"Enclosing {name} for a changed line",
            excerpt="\n".join(lines[start - 1:end]),
        ))
    return evidence


def search_symbol(repo: Path, head_sha: str, symbol: str, limit: int = 8) -> list[Evidence]:
    if not re.fullmatch(r"[A-Za-z_]\w*", symbol):
        return []
    try:
        paths = run_git(repo, "ls-tree", "-r", "--name-only", head_sha).splitlines()
    except Exception:
        return []
    results: list[Evidence] = []
    pattern = re.compile(rf"\b{re.escape(symbol)}\b")
    for path in paths:
        if not path.endswith(".py"):
            continue
        try:
            content = file_at_revision(repo, head_sha, path)
        except Exception:
            continue
        for index, line in enumerate(content.splitlines(), 1):
            if pattern.search(line):
                results.append(Evidence(
                    path=path,
                    start_line=index,
                    end_line=index,
                    kind="test" if "test" in path.lower() else "repository_context",
                    reason=f"Reference to symbol {symbol}",
                    excerpt=line.strip(),
                ))
                if len(results) >= limit:
                    return results
    return results
