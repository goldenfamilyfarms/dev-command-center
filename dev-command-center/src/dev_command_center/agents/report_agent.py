from __future__ import annotations
from datetime import date, timedelta
from pathlib import Path
from dev_command_center.integrations.llm import LLMClient
from dev_command_center.utils.paths import today_file
from dev_command_center.utils.markdown import write_doc

class ReportAgent:
    def __init__(self):
        self.llm = LLMClient()

    def standup(self) -> Path:
        log_path = today_file("logs/daily")
        push_path = today_file("reports/push_summaries")
        content = ""
        if log_path.exists(): content += f"\n# Daily Log\n{log_path.read_text()}\n"
        if push_path.exists(): content += f"\n# Push Summary\n{push_path.read_text()}\n"
        prompt = f"""
Create a concise standup report from today's development activity.
Format:
- Worked on
- Completed
- Blockers / needs feedback
- Learned
- Next steps

Source material:
{content or 'No logs found.'}
"""
        summary = self.llm.summarize(prompt, "Daily Standup")
        path = today_file("reports/daily")
        write_doc(path, "Daily Standup Report", {"Standup": summary})
        return path

    def weekly_summary(self) -> Path:
        today = date.today()
        # Collect the last 7 days of logs and push summaries
        content = ""
        for i in range(7):
            day = today - timedelta(days=i)
            for base in ["logs/daily", "reports/push_summaries", "reports/mr_summaries"]:
                p = Path(base) / f"{day.isoformat()}.md"
                if p.exists():
                    content += f"\n\n---\n# {day.isoformat()} — {base}\n{p.read_text()}\n"
        prompt = f"""
Create a weekly engineering summary from this week's development activity.
Format:
## What I shipped
## Key technical decisions made
## Problems solved
## What I learned
## Blockers or open questions
## Next week priorities
## Career artifacts produced (MR descriptions, ADRs, runbooks, etc.)

Source material:
{content or 'No logs found for this week.'}
"""
        summary = self.llm.summarize(prompt, "Weekly Summary")
        path = Path("reports/daily") / f"weekly-summary-{today.isoformat()}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_doc(path, f"Weekly Summary — {today.isoformat()}", {"Summary": summary})
        return path
