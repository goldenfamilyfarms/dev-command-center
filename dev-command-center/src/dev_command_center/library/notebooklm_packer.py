"""NotebookLM Pack Generator — creates source manifests and prompt packs per domain.

For each domain, generates:
  - source_manifest.md (which chapters to upload)
  - audio_overview_prompt.md
  - report_prompt.md
  - infographic_prompt.md
  - slide_deck_prompt.md
"""
from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass

from dev_command_center.library.scanner import LibraryIndex, ChapterEntry


@dataclass
class NotebookLMPack:
    domain: str
    chapters: list[ChapterEntry]
    output_dir: Path


def group_chapters_by_domain(index: LibraryIndex) -> dict[str, list[ChapterEntry]]:
    """Group all classified chapters by their primary domain."""
    groups: dict[str, list[ChapterEntry]] = {}
    for book in index.books:
        for ch in book.chapters:
            for domain in ch.domains:
                groups.setdefault(domain, []).append(ch)
    return groups


def generate_packs(index: LibraryIndex, output_root: str | Path) -> list[Path]:
    """Generate NotebookLM packs for each domain."""
    root = Path(output_root)
    groups = group_chapters_by_domain(index)
    created = []

    for domain, chapters in sorted(groups.items()):
        pack_dir = root / domain
        pack_dir.mkdir(parents=True, exist_ok=True)

        # Source manifest
        manifest = pack_dir / "source_manifest.md"
        lines = [f"# NotebookLM Source Pack — {domain.replace('_', ' ').title()}", ""]
        lines.append(f"Upload these {len(chapters)} chapters as sources in NotebookLM:\n")
        lines.append("| # | Book | Chapter | File |")
        lines.append("|---|------|---------|------|")
        for i, ch in enumerate(chapters, 1):
            lines.append(f"| {i} | {ch.book_title} | {ch.chapter_title} | `{ch.file_path}` |")
        manifest.write_text("\n".join(lines), encoding="utf-8")

        # Audio prompt
        _write_prompt(pack_dir / "audio_overview_prompt.md", domain, chapters,
            "Generate a 10-minute audio overview as a conversation between two senior engineers.",
            "Walk through the key concepts, connect them to real production systems, "
            "and end with 3 questions the listener should be able to answer.")

        # Report prompt
        _write_prompt(pack_dir / "report_prompt.md", domain, chapters,
            "Write a technical reference report suitable for a Staff Engineer audience.",
            "Structure with clear sections, include practical examples, CLI commands where relevant, "
            "and end with a checklist or decision framework.")

        # Infographic prompt
        _write_prompt(pack_dir / "infographic_prompt.md", domain, chapters,
            "Create the text layout for a technical infographic or reference card.",
            "Use comparison tables, decision flowcharts, and annotated diagrams described in text. "
            "Make it suitable for printing as a 1-page A4 reference.")

        # Slide deck prompt
        _write_prompt(pack_dir / "slide_deck_prompt.md", domain, chapters,
            "Generate a slide deck outline for a team architecture review or teaching session.",
            "Include 6-10 slides. Each slide should have a title, key points, and a discussion question or exercise.")

        created.append(pack_dir)

    return created


def _write_prompt(path: Path, domain: str, chapters: list[ChapterEntry], instruction: str, detail: str):
    domain_title = domain.replace("_", " ").title()
    source_list = "\n".join(f"- {ch.book_title}: {ch.chapter_title}" for ch in chapters[:15])
    content = f"""# {domain_title} — {path.stem.replace('_', ' ').title()}

## Instruction

{instruction}

Topic: {domain_title}

{detail}

## Sources to reference

{source_list}

## Style

- Explain like a senior engineer mentoring a mid-level developer
- Avoid dense academic jargon
- Preserve technical accuracy
- Emphasize mental models, real-world use cases, tradeoffs, and implementation
- Connect concepts to Kubernetes, cloud, and production systems where relevant
"""
    path.write_text(content, encoding="utf-8")
