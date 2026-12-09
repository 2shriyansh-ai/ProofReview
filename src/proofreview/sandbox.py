from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


class SandboxUnavailable(RuntimeError):
    pass


def run_python_tests(repo: Path, timeout_seconds: int = 120) -> dict:
    """Execute tests in a disposable, network-disabled Docker container."""
    if not shutil.which("docker"):
        raise SandboxUnavailable("Docker is required for untrusted test execution")
    command = [
        "docker", "run", "--rm", "--network", "none", "--read-only",
        "--cpus", "1", "--memory", "512m", "--pids-limit", "128",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=128m",
        "-v", f"{repo.resolve()}:/workspace:ro", "-w", "/workspace",
        "python:3.13-slim", "python", "-m", "unittest", "discover", "-v",
    ]
    result = subprocess.run(command, text=True, capture_output=True, timeout=timeout_seconds, check=False)
    return {"returncode": result.returncode, "stdout": result.stdout[-10000:], "stderr": result.stderr[-10000:]}
