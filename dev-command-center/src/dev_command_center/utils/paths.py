from __future__ import annotations
from pathlib import Path
import os
import yaml

ROOT = Path.cwd()


def load_settings() -> dict:
    cfg = ROOT / "config" / "settings.yaml"
    data = {}
    if cfg.exists():
        data = yaml.safe_load(cfg.read_text()) or {}
    data.setdefault("vault_path", os.getenv("DCC_VAULT_PATH", "./"))
    data.setdefault("default_branch", os.getenv("DCC_DEFAULT_BRANCH", "main"))
    return data


def ensure_dirs() -> None:
    for p in [
        "logs/daily", "logs/global", "reports/daily", "reports/push_summaries",
        "reports/mr_summaries", "commands", "knowledge", "automation/tests", "outputs"
    ]:
        (ROOT / p).mkdir(parents=True, exist_ok=True)


def today_file(base: str, suffix: str = ".md") -> Path:
    from datetime import date
    p = ROOT / base / f"{date.today().isoformat()}{suffix}"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p
