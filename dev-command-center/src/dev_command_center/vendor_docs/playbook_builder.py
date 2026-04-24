"""Playbook Builder — turns crawled vendor docs into quick-reference playbooks.

Each playbook is a structured Markdown file with:
- Plain-English explanation
- When to use it
- Mental model
- Core workflow
- Key config examples
- Common mistakes
- Troubleshooting checklist
- Interview/architecture explanation
- Source links
"""
from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from dev_command_center.vendor_docs.crawler import DocPage
from dev_command_center.integrations.llm import LLMClient


class PlaybookBuilder:
    def __init__(self, vendor: str, cache_dir: str | Path = "outputs/vendor_docs"):
        self.vendor = vendor
        self.cache_dir = Path(cache_dir) / vendor
        self.playbooks_dir = self.cache_dir / "playbooks"
        self.playbooks_dir.mkdir(parents=True, exist_ok=True)
        self.llm = LLMClient()

    def load_pages(self) -> list[DocPage]:
        """Load cached pages from raw_pages directory."""
        raw_dir = self.cache_dir / "raw_pages"
        pages = []
        if not raw_dir.exists():
            return pages
        for f in sorted(raw_dir.glob("*.json")):
            data = json.loads(f.read_text())
            pages.append(DocPage(**data))
        return pages

    def group_by_topic(self, pages: list[DocPage]) -> dict[str, list[DocPage]]:
        """Group pages by product area / topic."""
        groups: dict[str, list[DocPage]] = defaultdict(list)
        for page in pages:
            topic = page.product_area or "general"
            # Normalize topic names
            topic = topic.lower().replace("-", "_").replace(" ", "_")
            groups[topic].append(page)
        return dict(groups)

    def build_playbook(self, topic: str, pages: list[DocPage]) -> Path:
        """Generate a playbook for a single topic."""
        # Collect source material
        titles = [p.title for p in pages[:20]]
        headings = []
        snippets = []
        source_urls = []
        for p in pages[:15]:
            headings.extend(p.headings[:10])
            snippets.extend(p.code_snippets[:5])
            source_urls.append(p.url)

        topic_title = topic.replace("_", " ").title()
        vendor_title = self.vendor.title()

        prompt = f"""
Create a quick-reference playbook for: {vendor_title} — {topic_title}

Source pages analyzed: {len(pages)}
Key page titles: {', '.join(titles[:10])}
Key headings found: {', '.join(headings[:20])}

Generate the playbook with these exact sections:

# {topic_title} ({vendor_title})

## What this is
Plain-English explanation of what this feature/concept does.

## When to use it
Real-world use cases (3-5 bullet points).

## Mental model
Explain the concept simply — how to think about it.

## Core workflow
Step-by-step usage (numbered list, 5-8 steps).

## Key configuration examples
Include 2-3 short, useful config/code snippets.

## Common mistakes
What people usually misunderstand (3-5 items).

## Troubleshooting checklist
Fast diagnosis steps when something goes wrong (5-7 items).

## Interview / architecture explanation
How to explain this concept clearly in 2-3 sentences for an interview or design review.

## Related concepts
Links to nearby concepts in the {vendor_title} ecosystem.

Keep it practical, concise, and written for a senior engineer who needs to get productive fast.
"""
        content = self.llm.summarize(prompt, f"{vendor_title} — {topic_title} Playbook")

        # Add source links footer
        content += "\n\n## Source links\n\n"
        for url in source_urls[:10]:
            content += f"- {url}\n"
        content += f"\n---\n*Generated from {len(pages)} {vendor_title} documentation pages. "
        content += "Content summarized for personal study — refer to original docs for authoritative information.*\n"

        path = self.playbooks_dir / f"{topic}.md"
        path.write_text(content, encoding="utf-8")
        return path

    def build_all(self, pages: list[DocPage] | None = None) -> list[Path]:
        """Build playbooks for all topics."""
        if pages is None:
            pages = self.load_pages()
        if not pages:
            print(f"  No cached pages found for {self.vendor}. Run 'dcc vendor-crawl' first.")
            return []

        groups = self.group_by_topic(pages)
        paths = []
        for topic, topic_pages in sorted(groups.items()):
            if len(topic_pages) < 2:
                continue  # Skip topics with too few pages
            print(f"  Building playbook: {topic} ({len(topic_pages)} pages)")
            path = self.build_playbook(topic, topic_pages)
            paths.append(path)
        return paths


class ComparisonBuilder:
    """Builds Grafana vs Datadog comparison guides."""

    def __init__(self, cache_dir: str | Path = "outputs/vendor_docs"):
        self.cache_dir = Path(cache_dir)
        self.comparisons_dir = self.cache_dir / "comparisons"
        self.comparisons_dir.mkdir(parents=True, exist_ok=True)
        self.llm = LLMClient()

    def build_comparison(self, topic: str, grafana_pages: list[DocPage], datadog_pages: list[DocPage]) -> Path:
        g_titles = [p.title for p in grafana_pages[:10]]
        d_titles = [p.title for p in datadog_pages[:10]]

        prompt = f"""
Create a comparison guide: Grafana vs Datadog — {topic.replace('_', ' ').title()}

Grafana pages analyzed: {len(grafana_pages)} (titles: {', '.join(g_titles[:5])})
Datadog pages analyzed: {len(datadog_pages)} (titles: {', '.join(d_titles[:5])})

Format:

# Grafana vs Datadog — {topic.replace('_', ' ').title()}

## What both tools do
Brief overview of the capability.

## Where Grafana is stronger
3-5 specific advantages with reasoning.

## Where Datadog is stronger
3-5 specific advantages with reasoning.

## Operational tradeoffs
Self-hosted vs SaaS, complexity, team size considerations.

## Cost and cardinality considerations
How each handles high-cardinality data and what it costs.

## Best-fit use cases
When to choose each (3 scenarios per tool).

## How to explain it as a solutions architect
2-3 sentence explanation for a design review or interview.

Write for a senior engineer evaluating both platforms.
"""
        content = self.llm.summarize(prompt, f"Grafana vs Datadog — {topic}")
        path = self.comparisons_dir / f"{topic}_comparison.md"
        path.write_text(content, encoding="utf-8")
        return path

    def build_all(self) -> list[Path]:
        """Build comparison guides for common topics."""
        topics = [
            "overview", "logs", "metrics", "traces", "dashboards",
            "alerting", "kubernetes_monitoring", "opentelemetry",
            "cost_and_cardinality", "architecture_tradeoffs",
        ]
        paths = []
        for topic in topics:
            print(f"  Building comparison: {topic}")
            # Load pages for each vendor matching this topic
            g_pages = self._load_topic_pages("grafana", topic)
            d_pages = self._load_topic_pages("datadog", topic)
            path = self.build_comparison(topic, g_pages, d_pages)
            paths.append(path)
        return paths

    def _load_topic_pages(self, vendor: str, topic: str) -> list[DocPage]:
        raw_dir = self.cache_dir / vendor / "raw_pages"
        if not raw_dir.exists():
            return []
        pages = []
        keywords = topic.lower().replace("_", " ").split()
        for f in raw_dir.glob("*.json"):
            data = json.loads(f.read_text())
            page = DocPage(**data)
            text = f"{page.title} {page.product_area} {' '.join(page.headings[:5])}".lower()
            if any(kw in text for kw in keywords):
                pages.append(page)
        return pages[:15]
