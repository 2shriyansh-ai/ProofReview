from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


def available_tools() -> dict[str, bool]:
    return {name: shutil.which(name) is not None for name in ("ruff", "mypy", "semgrep")}


def run_static_tools(repo: Path, paths: list[str]) -> list[dict]:
    """Run installed analyzers safely without a shell and normalize their raw output."""
    output: list[dict] = []
    targets = [str(repo / path) for path in paths]
    if not targets:
        return output
    commands = []
    if shutil.which("ruff"):
        commands.append(("ruff", ["ruff", "check", "--output-format", "json", *targets]))
    if shutil.which("semgrep"):
        commands.append(("semgrep", ["semgrep", "--config", "auto", "--json", *targets]))
    for name, command in commands:
        result = subprocess.run(command, text=True, capture_output=True, check=False, timeout=120)
        try:
            parsed = json.loads(result.stdout or "[]")
        except json.JSONDecodeError:
            parsed = {"error": result.stderr.strip(), "returncode": result.returncode}
        output.append({"tool": name, "result": parsed})
    return output
