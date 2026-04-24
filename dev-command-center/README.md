# Developer Command Center (`dcc`)

A Python CLI that turns your daily engineering work into permanent, reusable knowledge and career artifacts — automatically.

Every commit, debug session, MR, and troubleshooting fix gets captured, summarized, and stored as Markdown you can search, link from Obsidian, and feed into NotebookLM.

---

## Install

```bash
cd dev-command-center
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
cp .env.example .env
dcc init
```

For Playwright navigation memory:
```bash
pip install -e ".[playwright]"
playwright install chromium
```

For LLM summaries (optional):
```bash
pip install -e ".[llm]"
# then set LLM_PROVIDER=openai and OPENAI_API_KEY in .env
```

---

## Daily workflow

```bash
# Morning
dcc devlog start --project my-feature
dcc git-agent status
dcc git-agent rebase-check

# During work — capture anything useful
dcc knowledge-agent command "git fetch origin && git rebase origin/main" "Rebase onto latest main" --category git
dcc knowledge-agent fix "Pod stuck in Terminating" "kubectl delete pod --force --grace-period=0"

# After commits
dcc git-agent summarize-push
dcc mr-agent draft

# End of day
dcc devlog end --notes "Finished middleware changes, MR ready for review."
dcc report-agent standup

# End of week
dcc report-agent weekly-summary

# Or run everything at once
dcc run-all --project my-feature
```

---

## All commands

### Dev logging
| Command | What it does |
|---|---|
| `dcc devlog start [--project NAME]` | Start a daily session log |
| `dcc devlog end [--notes TEXT]` | Close the session with notes |
| `dcc devlog capture TITLE BODY` | Capture a note mid-session |

### Git agent
| Command | What it does |
|---|---|
| `dcc git-agent status [--repo PATH]` | Show branch, last commit, working tree |
| `dcc git-agent rebase-check [--base main]` | Check if branch is behind origin |
| `dcc git-agent summarize-push [--base main]` | Generate a push summary from git diff |

### MR agent
| Command | What it does |
|---|---|
| `dcc mr-agent draft [--base main]` | Generate an MR description from git diff |
| `dcc mr-agent check-comments` | Check open MR comments (stub — add token) |

### Report agent
| Command | What it does |
|---|---|
| `dcc report-agent standup` | Generate today's standup from logs |
| `dcc report-agent weekly-summary` | Generate a weekly summary from 7 days of logs |

### Knowledge agent
| Command | What it does |
|---|---|
| `dcc knowledge-agent command CMD PURPOSE [--category CAT]` | Save a reusable CLI command |
| `dcc knowledge-agent fix ISSUE FIX` | Save a troubleshooting fix |

### Navigation memory agent
| Command | What it does |
|---|---|
| `dcc nav-agent init` | Create navigation memory folder structure |
| `dcc nav-agent new NAME [--url URL]` | Create a blank flow template to edit |
| `dcc nav-agent learn NAME URL` | Open browser, navigate manually, save selectors |
| `dcc nav-agent run NAME [--headed]` | Replay a saved navigation flow |
| `dcc nav-agent list` | List all saved flows |
| `dcc nav-agent record NAME [--url URL]` | Launch Playwright codegen to record a test |

### Test agent
| Command | What it does |
|---|---|
| `dcc test-agent record-template [--name NAME]` | Create a Playwright test scaffold |
| `dcc test-agent run-info` | Show how to run Playwright tests |

### Observability agent
| Command | What it does |
|---|---|
| `dcc otel-agent review-template` | Generate an observability review checklist |

### Utility
| Command | What it does |
|---|---|
| `dcc init` | Create all required output folders |
| `dcc run-all [--repo PATH] [--base BRANCH] [--project NAME]` | Run full daily workflow in one command |

---

## LLM summaries

By default everything runs in `offline` mode — raw git/log data is written to Markdown for manual review.

To enable AI summaries:
```bash
# .env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

Anthropic support is also wired — set `LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY`.

---

## Output structure

```text
logs/daily/YYYY-MM-DD.md          Daily session logs
reports/daily/YYYY-MM-DD.md       Standup reports
reports/daily/weekly-summary-*.md Weekly summaries
reports/push_summaries/            Push summaries per day
reports/mr_summaries/              MR descriptions per day
commands/<category>.md             Reusable CLI command memory
knowledge/troubleshooting.md       Troubleshooting fixes
automation/tests/                  Playwright test scripts
automation/navigation/flows/       Saved navigation flows (JSON + MD)
automation/navigation/selectors/   Selector maps per site
automation/navigation/snapshots/   HTML + screenshot captures
automation/navigation/storage/     Browser storage states
```

---

## Obsidian integration

Put this repo inside or next to your Obsidian vault. All outputs are plain Markdown.

Suggested vault structure:
```text
00_Daily/          → symlink or copy logs/daily/
01_Projects/
02_Learning/
03_Playbooks/
04_MRs/            → symlink reports/mr_summaries/
05_NotebookLM/
06_Labs/
07_Career/
99_Templates/
```

---

## Navigation memory — why it exists

Playwright MCP doesn't remember how to navigate a site across sessions. It's a real-time perception layer, not a memory layer.

`nav-agent` is the memory layer:

```text
dcc nav-agent learn grafana-login https://grafana.example.com
# Navigate to the login page manually, press Enter
# → saves selectors, screenshot, HTML snapshot

dcc nav-agent new grafana-login --url https://grafana.example.com
# Edit the generated JSON flow with the real steps

dcc nav-agent run grafana-login
# Replays the flow without needing MCP to re-discover the page
```

---

## Next steps

1. Add GitLab/GitHub token to `.env` and implement `mr-agent check-comments` with the API.
2. Add `notion-client` and implement `dcc sync-notion` to push standups to Notion.
3. Add the Packet Library scanner module (`packet-library-automation/`).
4. Add the Vendor Docs playbook builder (`vendor-docs-playbook-builder/`).
5. Wire `dcc nav-agent learn notebooklm` to persist NotebookLM navigation flows.

---

## Safety

This system never:
- Pushes to git automatically
- Creates MRs without your review
- Modifies Notion without explicit `sync-notion` command
- Deletes or moves original files

All outputs are Markdown files you review before using.
