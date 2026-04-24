from __future__ import annotations
from pathlib import Path
from dev_command_center.utils.markdown import append_section

class KnowledgeAgent:
    def capture_command(self, command: str, purpose: str, category: str = "debugging", example: str | None = None) -> Path:
        path = Path("commands") / f"{category}.md"
        body = f"Command:\n```bash\n{command}\n```\n\nPurpose:\n{purpose}\n"
        if example:
            body += f"\nExample:\n```bash\n{example}\n```\n"
        append_section(path, purpose[:80], body)
        return path

    def capture_fix(self, issue: str, fix: str) -> Path:
        path = Path("knowledge") / "troubleshooting.md"
        append_section(path, issue[:80], f"Issue:\n{issue}\n\nFix:\n{fix}")
        return path
