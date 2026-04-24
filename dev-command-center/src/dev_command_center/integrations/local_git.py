from __future__ import annotations
from pathlib import Path
from dev_command_center.utils.shell import run

class LocalGit:
    def __init__(self, repo_path: str | Path = "."):
        self.repo_path = Path(repo_path)

    def _git(self, *args: str):
        return run(["git", *args], cwd=self.repo_path)

    def current_branch(self) -> str:
        r = self._git("branch", "--show-current")
        return r.stdout or "unknown"

    def status_summary(self) -> str:
        branch = self.current_branch()
        status = self._git("status", "--short").stdout or "Clean working tree"
        last_commit = self._git("log", "-1", "--pretty=%h %s").stdout or "No commits found"
        return f"Branch: {branch}\nLast commit: {last_commit}\n\nStatus:\n{status}"

    def diff_summary(self, base_branch: str = "main") -> dict:
        self._git("fetch", "origin")
        base = f"origin/{base_branch}"
        files = self._git("diff", "--name-status", f"{base}...HEAD").stdout
        stat = self._git("diff", "--stat", f"{base}...HEAD").stdout
        commits = self._git("log", "--oneline", f"{base}..HEAD").stdout
        diff = self._git("diff", "--", ":!*.lock", f"{base}...HEAD").stdout
        if len(diff) > 18000:
            diff = diff[:18000] + "\n\n[Diff truncated for summary]"
        return {"base": base, "branch": self.current_branch(), "files": files, "stat": stat, "commits": commits, "diff": diff}

    def is_behind(self, base_branch: str = "main") -> tuple[bool, str]:
        self._git("fetch", "origin")
        branch = self.current_branch()
        r = self._git("rev-list", "--left-right", "--count", f"{branch}...origin/{base_branch}")
        if r.returncode != 0:
            return False, r.stderr
        ahead, behind = (r.stdout.split() + ["0", "0"])[:2]
        return int(behind) > 0, f"ahead={ahead}, behind={behind} compared to origin/{base_branch}"
