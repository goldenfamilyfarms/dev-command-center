from __future__ import annotations
from pathlib import Path
from dev_command_center.integrations.git_provider import GitProvider
from dev_command_center.integrations.llm import LLMClient
from dev_command_center.utils.markdown import write_doc
from dev_command_center.utils.paths import today_file

class GitAgent:
    def __init__(self, repo_path: str = ".", base_branch: str = "main"):
        self.repo = GitProvider(repo_path)
        self.base_branch = base_branch
        self.llm = LLMClient()

    def status(self) -> str:
        return self.repo.status_summary()

    def rebase_check(self) -> str:
        behind, msg = self.repo.is_behind(self.base_branch)
        if behind:
            return f"Branch is behind. {msg}\nSuggested command:\n git fetch origin && git rebase origin/{self.base_branch}"
        return f"Branch is not behind. {msg}"

    def summarize_push(self) -> Path:
        data = self.repo.push_summary(self.base_branch)
        prompt = f"""
Create a clear developer push summary from this git data.
Include: what changed, why it matters, files affected, risks, testing notes, and how to explain it in code review.

Branch: {data['branch']}
Base: {data['base']}

Commits:
{data['commits']}

Files:
{data['files']}

Stat:
{data['stat']}

Diff excerpt:
{data['diff']}
"""
        summary = self.llm.summarize(prompt, "Push Summary")
        path = today_file("reports/push_summaries")
        write_doc(path, f"Push Summary - {data['branch']}", {
            "Generated Summary": summary,
            "Raw Changed Files": data["files"] or "No changed files detected.",
            "Raw Commit List": data["commits"] or "No commits ahead of base detected.",
        })
        return path
