"""GitLab and GitHub API clients for MR/PR operations.

Usage:
    client = get_hosting_client()
    mrs = client.list_open_mrs("my-repo")
    comments = client.get_mr_comments("my-repo", 42)
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Protocol

import requests


@dataclass
class MRComment:
    author: str
    body: str
    created_at: str
    resolved: bool = False
    url: str = ""


@dataclass
class MergeRequest:
    id: int
    title: str
    source_branch: str
    target_branch: str
    author: str
    state: str
    url: str
    comments: list[MRComment] = field(default_factory=list)
    updated_at: str = ""


class GitHostingClient(Protocol):
    def list_open_mrs(self, repo: str) -> list[MergeRequest]: ...
    def get_mr_comments(self, repo: str, mr_id: int) -> list[MRComment]: ...
    def get_my_mrs(self, repo: str) -> list[MergeRequest]: ...


class GitHubClient:
    def __init__(self):
        self.token = os.getenv("GITHUB_TOKEN", "")
        self.owner = os.getenv("GITHUB_OWNER", "")
        self.base = "https://api.github.com"
        if not self.token:
            raise RuntimeError("GITHUB_TOKEN not set. Add it to .env")

    def _headers(self) -> dict:
        return {"Authorization": f"token {self.token}", "Accept": "application/vnd.github+json"}

    def _get(self, path: str) -> list | dict:
        r = requests.get(f"{self.base}{path}", headers=self._headers(), timeout=15)
        r.raise_for_status()
        return r.json()

    def list_open_mrs(self, repo: str) -> list[MergeRequest]:
        data = self._get(f"/repos/{self.owner}/{repo}/pulls?state=open&per_page=50")
        return [MergeRequest(
            id=pr["number"], title=pr["title"],
            source_branch=pr["head"]["ref"], target_branch=pr["base"]["ref"],
            author=pr["user"]["login"], state=pr["state"],
            url=pr["html_url"], updated_at=pr.get("updated_at", ""),
        ) for pr in data]

    def get_mr_comments(self, repo: str, mr_id: int) -> list[MRComment]:
        # PR review comments (inline on code)
        reviews = self._get(f"/repos/{self.owner}/{repo}/pulls/{mr_id}/comments?per_page=100")
        # Issue-style comments (general discussion)
        issue_comments = self._get(f"/repos/{self.owner}/{repo}/issues/{mr_id}/comments?per_page=100")
        comments = []
        for c in reviews:
            comments.append(MRComment(
                author=c["user"]["login"], body=c["body"],
                created_at=c["created_at"], url=c["html_url"],
            ))
        for c in issue_comments:
            comments.append(MRComment(
                author=c["user"]["login"], body=c["body"],
                created_at=c["created_at"], url=c["html_url"],
            ))
        return sorted(comments, key=lambda c: c.created_at)

    def get_my_mrs(self, repo: str) -> list[MergeRequest]:
        # GitHub doesn't filter by author directly on pulls, so we filter client-side
        all_prs = self.list_open_mrs(repo)
        user_data = self._get("/user")
        me = user_data["login"]
        return [pr for pr in all_prs if pr.author == me]


class GitLabClient:
    def __init__(self):
        self.token = os.getenv("GITLAB_TOKEN", "")
        self.base = os.getenv("GITLAB_BASE_URL", "https://gitlab.com").rstrip("/")
        if not self.token:
            raise RuntimeError("GITLAB_TOKEN not set. Add it to .env")

    def _headers(self) -> dict:
        return {"PRIVATE-TOKEN": self.token}

    def _get(self, path: str) -> list | dict:
        r = requests.get(f"{self.base}/api/v4{path}", headers=self._headers(), timeout=15)
        r.raise_for_status()
        return r.json()

    def _project_id(self, repo: str) -> str:
        """repo can be 'group/project' or a numeric ID."""
        return requests.utils.quote(repo, safe="")

    def list_open_mrs(self, repo: str) -> list[MergeRequest]:
        pid = self._project_id(repo)
        data = self._get(f"/projects/{pid}/merge_requests?state=opened&per_page=50")
        return [MergeRequest(
            id=mr["iid"], title=mr["title"],
            source_branch=mr["source_branch"], target_branch=mr["target_branch"],
            author=mr["author"]["username"], state=mr["state"],
            url=mr["web_url"], updated_at=mr.get("updated_at", ""),
        ) for mr in data]

    def get_mr_comments(self, repo: str, mr_id: int) -> list[MRComment]:
        pid = self._project_id(repo)
        data = self._get(f"/projects/{pid}/merge_requests/{mr_id}/notes?per_page=100&sort=asc")
        return [MRComment(
            author=n["author"]["username"], body=n["body"],
            created_at=n["created_at"], resolved=n.get("resolved", False),
            url=f"{self.base}/{repo}/-/merge_requests/{mr_id}#note_{n['id']}",
        ) for n in data if not n.get("system", False)]

    def get_my_mrs(self, repo: str) -> list[MergeRequest]:
        pid = self._project_id(repo)
        data = self._get(f"/projects/{pid}/merge_requests?state=opened&scope=created_by_me&per_page=50")
        return [MergeRequest(
            id=mr["iid"], title=mr["title"],
            source_branch=mr["source_branch"], target_branch=mr["target_branch"],
            author=mr["author"]["username"], state=mr["state"],
            url=mr["web_url"], updated_at=mr.get("updated_at", ""),
        ) for mr in data]


def get_hosting_client() -> GitHostingClient:
    provider = os.getenv("GIT_PROVIDER", "github").lower()
    if provider == "gitlab":
        return GitLabClient()
    return GitHubClient()
