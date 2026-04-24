from __future__ import annotations
from pathlib import Path

class TestAgent:
    def record_template(self, name: str) -> Path:
        path = Path("automation/tests") / f"{name}.spec.ts"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("""import { test, expect } from '@playwright/test';

test('recorded workflow placeholder', async ({ page }) => {
  // Replace with recorded steps:
  // await page.goto('https://example.com');
  // await expect(page).toHaveTitle(/Example/);
});
""", encoding="utf-8")
        return path

    def run_instructions(self) -> str:
        return "Install Playwright with: npm init playwright@latest. Then run: npx playwright test automation/tests"
