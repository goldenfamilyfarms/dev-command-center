"""Domain classifier — assigns domains to books and chapters by title matching.

Uses rules from config/domains.yaml first. Falls back to LLM only when confidence is low.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from dev_command_center.library.scanner import LibraryIndex


# Default rules if no domains.yaml exists
DEFAULT_RULES: dict[str, list[str]] = {
    "kubernetes": ["kubernetes", "k8s", "kubectl", "helm", "pod", "container orchestration", "eks", "aks", "gke", "statefulset", "operator"],
    "docker": ["docker", "container", "dockerfile", "containerd", "runc", "oci"],
    "python": ["python", "django", "flask", "fastapi", "pytest", "asyncio", "pep"],
    "go": ["golang", "go programming", "goroutine", "channel", "mastering go"],
    "cpp": ["c++", "cpp", "stl", "cmake"],
    "dsa": ["algorithm", "data structure", "sorting", "searching", "graph", "tree", "heap", "dynamic programming", "big o", "complexity"],
    "system_design": ["system design", "scalability", "distributed", "microservice", "load balancer", "caching", "sharding", "replication", "consensus", "raft"],
    "cloud_aws": ["aws", "amazon", "ec2", "s3", "lambda", "cloudformation", "eks", "iam", "vpc", "rds", "dynamodb", "solutions architect"],
    "cloud_azure": ["azure", "aks"],
    "cloud_gcp": ["gcp", "google cloud", "gke"],
    "devops": ["devops", "ci/cd", "cicd", "jenkins", "gitlab ci", "github actions", "terraform", "ansible"],
    "linux": ["linux", "kernel", "namespace", "cgroup", "ebpf", "systemd", "operating system"],
    "networking": ["networking", "tcp", "dns", "http", "tls", "vpn", "bgp", "routing"],
    "databases": ["database", "sql", "nosql", "postgresql", "mysql", "mongodb", "redis", "cassandra", "index"],
    "observability": ["observability", "monitoring", "grafana", "datadog", "prometheus", "loki", "tempo", "opentelemetry", "tracing", "metrics", "logging"],
    "security": ["security", "authentication", "authorization", "rbac", "encryption", "tls", "iam", "secrets"],
    "ai_ml": ["machine learning", "deep learning", "neural", "tensorflow", "pytorch", "nlp", "ai", "llm"],
    "sre": ["sre", "site reliability", "incident", "postmortem", "slo", "sli", "error budget"],
    "software_architecture": ["architecture", "design pattern", "clean code", "solid", "domain driven", "microservice", "monolith"],
    "math": ["math", "statistics", "linear algebra", "calculus", "probability"],
}


def load_rules(config_path: str | Path | None = None) -> dict[str, list[str]]:
    if config_path:
        p = Path(config_path)
        if p.exists():
            data = yaml.safe_load(p.read_text()) or {}
            return data.get("domains", DEFAULT_RULES)
    return DEFAULT_RULES


def classify_text(text: str, rules: dict[str, list[str]]) -> list[str]:
    """Return all matching domains for a given text string."""
    text_lower = text.lower()
    matches = []
    for domain, keywords in rules.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                matches.append(domain)
                break
    return matches


def classify_index(index: LibraryIndex, config_path: str | Path | None = None) -> LibraryIndex:
    """Classify every book and chapter in the index by domain."""
    rules = load_rules(config_path)

    for book in index.books:
        book.domains = classify_text(book.title, rules)
        for chapter in book.chapters:
            # Classify using both book title and chapter title for better coverage
            combined = f"{chapter.book_title} {chapter.chapter_title}"
            chapter.domains = classify_text(combined, rules)
            if not chapter.domains:
                chapter.domains = book.domains.copy()

    return index
