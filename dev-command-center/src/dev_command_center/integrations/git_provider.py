from __future__ import annotations
from pathlib import Path
from .local_git import LocalGit

class GitProvider:
    def __init__(self, repo_path: str | Path = "."):
        self.local = LocalGit(repo_path)

    def status_summary(self) -> str:
        return self.local.status_summary()

    def push_summary(self, base_branch: str = "main") -> dict:
        return self.local.diff_summary(base_branch)

    def is_behind(self, base_branch: str = "main") -> tuple[bool, str]:
        return self.local.is_behind(base_branch)
