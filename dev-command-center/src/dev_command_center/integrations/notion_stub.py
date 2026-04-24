from __future__ import annotations
from pathlib import Path

class NotionSync:
    def sync_markdown(self, path: Path, database_id: str | None = None) -> str:
        return f"Notion sync stub: would sync {path} to database {database_id or '[unset]'}"
