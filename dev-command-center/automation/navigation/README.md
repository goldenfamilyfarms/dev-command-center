# Navigation Memory

This folder persists what Playwright MCP does not remember across sessions.

- `flows/` — reusable JSON + Markdown navigation flows
- `selectors/` — discovered selector maps
- `snapshots/` — HTML and screenshot captures
- `storage/` — optional browser storage state; do not commit secrets

## Workflow

```bash
dcc nav-agent init
dcc nav-agent learn grafana-login --url https://grafana.example.com/login --headed
dcc nav-agent new grafana-login --base-url https://grafana.example.com/login
# edit automation/navigation/flows/grafana-login.json
dcc nav-agent run grafana-login --headed
```
