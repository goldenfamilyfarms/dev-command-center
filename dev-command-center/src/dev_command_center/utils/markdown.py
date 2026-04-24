from __future__ import annotations
from datetime import datetime
from pathlib import Path


def append_section(path: Path, title: str, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with path.open("a", encoding="utf-8") as f:
        f.write(f"\n\n## {title}\n\n")
        f.write(f"_Captured: {timestamp}_\n\n")
        f.write(body.strip() + "\n")


def write_doc(path: Path, title: str, sections: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# {title}", ""]
    for heading, body in sections.items():
        lines += [f"## {heading}", "", body.strip(), ""]
    path.write_text("\n".join(lines), encoding="utf-8")
