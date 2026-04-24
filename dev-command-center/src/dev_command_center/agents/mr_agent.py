from __future__ import annotations

from pathlib import Path

from dev_command_center.agents.git_agent import GitAgent
from dev_command_center.integrations.llm import LLMClient
from dev_command_center.utils.paths import today_file
from dev_command_center.utils.markdown import write_doc


class MRAgent:
    def __init__(self, repo_path: str = ".", base_branch: str = "main"):
        self.git = GitAgent(repo_path, base_branch)
        self.llm = LLMClient()

    def draft_description(self) -> Path:
        data = self.git.repo.push_summary(self.git.base_branch)
        prompt = f"""
Create a merge request description from this git data.
Include Summary, Why, Implementation Notes, Testing, Risks, Review Focus, and Rollback Plan.

Branch: {data['branch']}
Base: {data['base']}
Commits:\n{data['commits']}
Files:\n{data['files']}
Diff excerpt:\n{data['diff']}
"""
        body = self.llm.summarize(prompt, "Merge Request Description")
        path = today_file("reports/mr_summaries")
        write_doc(path, f"MR Draft - {data['branch']}", {"Description": body})
        return path

    def check_comments(self, repo: str | None = None) -> str:
        """Fetch open MRs and their unresolved comments from GitHub/GitLab."""
        try:
            from dev_command_center.integrations.git_hosting import get_hosting_client
        except Exception:
            return "Git hosting integration not available. Install requests: pip install requests"

        try:
            client = get_hosting_client()
        except RuntimeError as e:
            return f"Not configured: {e}\nSet GITHUB_TOKEN or GITLAB_TOKEN in .env"

        if not repo:
            # Try to infer repo name from git remote
            from dev_command_center.utils.shell import run
            result = run(["git", "remote", "get-url", "origin"])
            if result.returncode == 0 and result.stdout:
                url = result.stdout.strip()
                # Extract owner/repo from git URL
                for prefix in ["git@github.com:", "git@gitlab.com:", "https://github.com/", "https://gitlab.com/"]:
                    if url.startswith(prefix):
                        repo = url[len(prefix):].removesuffix(".git")
                        break
            if not repo:
                return "Could not detect repo. Pass --repo owner/repo-name"

        try:
            mrs = client.get_my_mrs(repo)
        except Exception as e:
            return f"API error: {e}"

        if not mrs:
            return f"No open MRs found for you in {repo}."

        lines = [f"# Open MRs in {repo}", ""]
        for mr in mrs:
            lines.append(f"## MR !{mr.id}: {mr.title}")
            lines.append(f"  Branch: {mr.source_branch} → {mr.target_branch}")
            lines.append(f"  URL: {mr.url}")
            lines.append(f"  Updated: {mr.updated_at}")

            try:
                comments = client.get_mr_comments(repo, mr.id)
                unresolved = [c for c in comments if not c.resolved]
                if unresolved:
                    lines.append(f"  **{len(unresolved)} unresolved comments:**")
                    for c in unresolved[-5:]:  # Show last 5
                        preview = c.body[:200].replace("\n", " ")
                        lines.append(f"    - @{c.author} ({c.created_at}): {preview}")
                else:
                    lines.append(f"  ✓ No unresolved comments ({len(comments)} total)")
            except Exception as e:
                lines.append(f"  Could not fetch comments: {e}")
            lines.append("")

        return "\n".join(lines)

    def list_open(self, repo: str | None = None) -> str:
        """List all open MRs in a repo."""
        try:
            from dev_command_center.integrations.git_hosting import get_hosting_client
            client = get_hosting_client()
        except Exception as e:
            return f"Not configured: {e}"

        if not repo:
            return "Pass --repo owner/repo-name"

        try:
            mrs = client.list_open_mrs(repo)
        except Exception as e:
            return f"API error: {e}"

        if not mrs:
            return f"No open MRs in {repo}."

        lines = [f"# Open MRs in {repo} ({len(mrs)} total)", ""]
        for mr in mrs:
            lines.append(f"- !{mr.id} [{mr.source_branch}] {mr.title} (@{mr.author})")
        return "\n".join(lines)
