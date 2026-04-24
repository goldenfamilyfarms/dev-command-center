from __future__ import annotations
import subprocess
from dataclasses import dataclass
from pathlib import Path

@dataclass
class CmdResult:
    command: str
    returncode: int
    stdout: str
    stderr: str


def run(command: list[str], cwd: str | Path | None = None, check: bool = False) -> CmdResult:
    proc = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    result = CmdResult(" ".join(command), proc.returncode, proc.stdout.strip(), proc.stderr.strip())
    if check and proc.returncode != 0:
        raise RuntimeError(f"Command failed: {result.command}\n{result.stderr}")
    return result
