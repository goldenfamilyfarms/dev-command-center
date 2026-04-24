from __future__ import annotations
from datetime import datetime
from pathlib import Path
from dev_command_center.utils.paths import today_file, ensure_dirs
from dev_command_center.utils.markdown import append_section

class DevLoggerAgent:
    def start(self, project: str | None = None) -> Path:
        ensure_dirs()
        path = today_file("logs/daily")
        append_section(path, "Session Start", f"Project: {project or 'General'}\nStarted: {datetime.now().isoformat(timespec='seconds')}")
        return path

    def end(self, notes: str | None = None) -> Path:
        path = today_file("logs/daily")
        append_section(path, "Session End", notes or "No closing notes provided.")
        return path

    def capture(self, title: str, body: str) -> Path:
        path = today_file("logs/daily")
        append_section(path, title, body)
        return path
