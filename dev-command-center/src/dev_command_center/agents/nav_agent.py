from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from rich.console import Console

console = Console()


@dataclass
class NavStep:
    action: str
    selector: str | None = None
    value: str | None = None
    url: str | None = None
    note: str | None = None


class NavigationMemoryAgent:
    """Persist browser navigation knowledge discovered through Playwright/MCP sessions.

    This agent intentionally writes everything to local files so Playwright/MCP does not
    have to remember site navigation across sessions. Treat these files as your reusable
    memory layer for UI testing, demos, and repetitive internal-tool workflows.
    """

    def __init__(self, root: str | Path = ".") -> None:
        self.root = Path(root)
        self.nav_root = self.root / "automation" / "navigation"
        self.flows_dir = self.nav_root / "flows"
        self.snapshots_dir = self.nav_root / "snapshots"
        self.selectors_dir = self.nav_root / "selectors"
        self.storage_dir = self.nav_root / "storage"
        for directory in [self.flows_dir, self.snapshots_dir, self.selectors_dir, self.storage_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    def init(self) -> list[Path]:
        readme = self.nav_root / "README.md"
        if not readme.exists():
            readme.write_text(
                """# Navigation Memory\n\nThis folder is the persistence layer for Playwright MCP/browser workflows.\n\n- `flows/` stores reusable JSON + Markdown navigation flows.\n- `selectors/` stores selector maps by site/workflow.\n- `snapshots/` stores HTML, screenshot, and page-structure captures.\n- `storage/` stores optional browser storage state files. Do not commit secrets.\n\nRecommended workflow:\n\n1. `dcc nav-agent learn my-flow --url https://example.com --headed`\n2. Navigate manually to the important page.\n3. Press Enter in the terminal.\n4. Review generated Markdown/JSON.\n5. Edit the JSON flow steps.\n6. Replay with `dcc nav-agent run my-flow`.\n""",
                encoding="utf-8",
            )
        return [self.nav_root, self.flows_dir, self.snapshots_dir, self.selectors_dir, self.storage_dir, readme]

    def record_with_codegen(self, name: str, url: str | None = None, language: str = "python") -> Path:
        """Launch Playwright codegen and save a reusable test script.

        Requires Node Playwright: `npm init playwright@latest` or `npm i -D @playwright/test`.
        """
        ext = "py" if language == "python" else "ts"
        output = self.root / "automation" / "tests" / f"{name}.spec.{ext}"
        output.parent.mkdir(parents=True, exist_ok=True)
        target = "python" if language == "python" else "playwright-test"
        cmd = ["npx", "playwright", "codegen", "--target", target, "-o", str(output)]
        if url:
            cmd.append(url)
        console.print(f"[cyan]Launching Playwright codegen:[/cyan] {' '.join(cmd)}")
        subprocess.run(cmd, check=True)
        return output

    def create_flow_template(self, name: str, base_url: str | None = None) -> tuple[Path, Path]:
        json_path = self.flows_dir / f"{name}.json"
        md_path = self.flows_dir / f"{name}.md"
        if json_path.exists():
            raise FileExistsError(f"Flow already exists: {json_path}")
        flow = {
            "name": name,
            "base_url": base_url or "",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "description": "Reusable navigation flow. Edit steps before replaying.",
            "steps": [
                asdict(NavStep(action="goto", url=base_url or "https://example.com", note="Open starting page")),
                asdict(NavStep(action="click", selector="text=Example", note="Replace with real selector")),
                asdict(NavStep(action="assert_visible", selector="body", note="Replace with expected UI state")),
            ],
        }
        json_path.write_text(json.dumps(flow, indent=2), encoding="utf-8")
        md_path.write_text(self._flow_markdown(flow), encoding="utf-8")
        return json_path, md_path

    def learn(self, name: str, url: str, headed: bool = True, save_storage: bool = False) -> tuple[Path, Path, Path | None]:
        """Open a browser, let the user navigate, then save page memory artifacts.

        This is the practical replacement for expecting MCP to remember prior pages.
        """
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:  # pragma: no cover - depends on optional install
            raise RuntimeError(
                "Python Playwright is not installed. Run: pip install -e '.[playwright]' && playwright install chromium"
            ) from exc

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        snapshot_base = self.snapshots_dir / f"{name}_{stamp}"
        selector_path = self.selectors_dir / f"{name}.json"
        md_path = self.flows_dir / f"{name}_learned.md"
        storage_path = self.storage_dir / f"{name}_storage_state.json" if save_storage else None

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=not headed)
            context = browser.new_context()
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded")
            console.print("[yellow]Navigate the site manually. Press Enter here when the important page/state is loaded.[/yellow]")
            input()
            title = page.title()
            current_url = page.url
            html = page.content()
            screenshot_path = snapshot_base.with_suffix(".png")
            html_path = snapshot_base.with_suffix(".html")
            page.screenshot(path=str(screenshot_path), full_page=True)
            html_path.write_text(html, encoding="utf-8")
            structure = page.evaluate(
                """() => {
                  const text = (el) => (el.innerText || el.getAttribute('aria-label') || el.getAttribute('title') || '').trim().slice(0, 120);
                  const css = (el) => {
                    if (el.id) return `#${el.id}`;
                    const testId = el.getAttribute('data-testid') || el.getAttribute('data-test') || el.getAttribute('data-cy');
                    if (testId) return `[data-testid="${testId}"]`;
                    const name = el.getAttribute('name');
                    if (name) return `${el.tagName.toLowerCase()}[name="${name}"]`;
                    const role = el.getAttribute('role');
                    if (role) return `${el.tagName.toLowerCase()}[role="${role}"]`;
                    return el.tagName.toLowerCase();
                  };
                  const collect = (selector) => Array.from(document.querySelectorAll(selector)).slice(0, 80).map(el => ({
                    tag: el.tagName.toLowerCase(),
                    role: el.getAttribute('role'),
                    type: el.getAttribute('type'),
                    name: el.getAttribute('name'),
                    text: text(el),
                    selector: css(el),
                    href: el.getAttribute('href')
                  }));
                  return {
                    title: document.title,
                    url: location.href,
                    headings: collect('h1,h2,h3'),
                    links: collect('a'),
                    buttons: collect('button,[role="button"]'),
                    inputs: collect('input,textarea,select')
                  };
                }"""
            )
            selector_path.write_text(json.dumps(structure, indent=2), encoding="utf-8")
            if storage_path:
                context.storage_state(path=str(storage_path))
            browser.close()

        md = self._learned_markdown(name, title, current_url, html_path, screenshot_path, selector_path, storage_path, structure)
        md_path.write_text(md, encoding="utf-8")
        return md_path, selector_path, storage_path

    def run(self, name: str, headed: bool = False) -> str:
        """Replay a JSON flow with simple Playwright actions."""
        flow_path = self.flows_dir / f"{name}.json"
        if not flow_path.exists():
            raise FileNotFoundError(f"Missing flow: {flow_path}. Create one with `dcc nav-agent new {name}`.")
        try:
            from playwright.sync_api import sync_playwright, expect
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "Python Playwright is not installed. Run: pip install -e '.[playwright]' && playwright install chromium"
            ) from exc

        flow = json.loads(flow_path.read_text(encoding="utf-8"))
        steps: list[dict[str, Any]] = flow.get("steps", [])
        executed: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=not headed)
            page = browser.new_page()
            for i, step in enumerate(steps, start=1):
                action = step.get("action")
                selector = step.get("selector")
                value = step.get("value")
                url = step.get("url")
                if action == "goto":
                    page.goto(url or flow.get("base_url"), wait_until="domcontentloaded")
                elif action == "click":
                    page.locator(selector).click()
                elif action == "fill":
                    page.locator(selector).fill(value or "")
                elif action == "press":
                    page.keyboard.press(value or "Enter")
                elif action == "assert_visible":
                    expect(page.locator(selector)).to_be_visible()
                elif action == "wait_for_selector":
                    page.wait_for_selector(selector)
                elif action == "wait":
                    page.wait_for_timeout(int(value or 1000))
                else:
                    raise ValueError(f"Unsupported action at step {i}: {action}")
                executed.append(f"{i}. {action} {selector or url or value or ''}".strip())
            browser.close()
        return "Executed flow:\n" + "\n".join(executed)

    def list_flows(self) -> str:
        flows = sorted(self.flows_dir.glob("*.json"))
        if not flows:
            return "No navigation flows found. Create one with: dcc nav-agent new my-flow"
        lines = ["# Navigation Flows", ""]
        for path in flows:
            data = json.loads(path.read_text(encoding="utf-8"))
            lines.append(f"- {path.stem}: {data.get('description', 'No description')}")
        return "\n".join(lines)

    def _flow_markdown(self, flow: dict[str, Any]) -> str:
        lines = [f"# Navigation Flow: {flow['name']}", "", f"Base URL: {flow.get('base_url', '')}", "", "## Steps", ""]
        for i, step in enumerate(flow.get("steps", []), start=1):
            lines.append(f"{i}. `{step.get('action')}` — `{step.get('selector') or step.get('url') or step.get('value') or ''}`")
            if step.get("note"):
                lines.append(f"   - {step['note']}")
        lines.extend(["", "## Notes", "", "Edit the JSON file with stable selectors before replaying."])
        return "\n".join(lines)

    def _learned_markdown(
        self,
        name: str,
        title: str,
        url: str,
        html_path: Path,
        screenshot_path: Path,
        selector_path: Path,
        storage_path: Path | None,
        structure: dict[str, Any],
    ) -> str:
        def bullet_items(items: list[dict[str, Any]], limit: int = 20) -> str:
            if not items:
                return "- None captured"
            lines = []
            for item in items[:limit]:
                label = item.get("text") or item.get("name") or item.get("selector") or item.get("tag")
                lines.append(f"- `{item.get('selector')}` — {label}")
            return "\n".join(lines)

        return f"""# Learned Navigation Memory: {name}

## Page
- Title: {title}
- URL: {url}

## Artifacts
- HTML snapshot: `{html_path}`
- Screenshot: `{screenshot_path}`
- Selector map: `{selector_path}`
- Storage state: `{storage_path if storage_path else 'not saved'}`

## Headings
{bullet_items(structure.get('headings', []))}

## Buttons
{bullet_items(structure.get('buttons', []))}

## Inputs
{bullet_items(structure.get('inputs', []))}

## Links
{bullet_items(structure.get('links', []))}

## Recommended Next Step
Create or edit `automation/navigation/flows/{name}.json` with the exact steps needed to replay this workflow.

Useful actions supported by `dcc nav-agent run`:
- `goto`
- `click`
- `fill`
- `press`
- `assert_visible`
- `wait_for_selector`
- `wait`
"""
