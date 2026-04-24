"""NotebookLM Playwright Runner — creates notebooks, uploads sources, runs prompts.

Uses persistent Chrome profile + env-based Google auto-login.
Browser stays alive for interaction using a threaded wait loop.
"""
from __future__ import annotations

import json
import os
import sys
import time
import threading
from pathlib import Path
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass
class RunResult:
    success: bool
    message: str
    artifact_name: str = ""


DEFAULT_PROFILE = Path("automation/navigation/storage/chrome-profile")

# Chromium flags that prevent the browser from dying when you click in it
# or when the terminal steals focus
CHROME_ARGS = [
    "--disable-backgrounding-occluded-windows",
    "--disable-renderer-backgrounding",
    "--disable-background-timer-throttling",
    "--disable-ipc-flooding-protection",
    "--no-first-run",
    "--no-default-browser-check",
]


class NotebookLMRunner:
    def __init__(
        self,
        profile_dir: str | Path | None = None,
        headed: bool = True,
        env_file: str | Path | None = None,
    ):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise RuntimeError(
                "Playwright not installed. Run:\n"
                "  pip install playwright\n"
                "  playwright install chromium"
            )

        # Load .env — check multiple locations
        for candidate in [
            env_file,
            Path(".env"),
            Path("../.env"),
            Path("../playwright-notebooklm/.env"),
        ]:
            if candidate and Path(candidate).exists():
                load_dotenv(Path(candidate))
                break

        self._pw = sync_playwright().start()

        profile = Path(profile_dir) if profile_dir else DEFAULT_PROFILE
        profile.mkdir(parents=True, exist_ok=True)

        self._context = self._pw.chromium.launch_persistent_context(
            user_data_dir=str(profile.resolve()),
            headless=not headed,
            viewport={"width": 1440, "height": 900},
            slow_mo=200,
            args=CHROME_ARGS,
        )
        self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
        self._page.set_default_timeout(20000)

        # Load selectors
        flow_path = Path("automation/navigation/flows/notebooklm.json")
        if flow_path.exists():
            self._selectors = json.loads(flow_path.read_text()).get("selectors", {})
        else:
            self._selectors = {}

    def _sel(self, key: str) -> str:
        return self._selectors.get(key, key)

    def _google_login(self) -> bool:
        """Auto-login to Google using credentials from .env."""
        email = os.getenv("GOOGLE_EMAIL", "")
        password = os.getenv("GOOGLE_PASSWORD", "")

        if not email or not password:
            print("GOOGLE_EMAIL or GOOGLE_PASSWORD not set in .env")
            print("Sign in manually in the browser window.")
            self._wait_for_user("Press Enter AFTER you've signed into Google...")
            return "notebooklm.google.com" in self._page.url

        print(f"Logging in as {email}...")
        try:
            # Email field
            email_input = self._page.locator('input[type="email"]')
            email_input.wait_for(state="visible", timeout=10000)
            email_input.fill(email)
            # Use #identifierNext specifically — it's the div that wraps the button
            self._page.locator("#identifierNext").click()
            self._page.wait_for_timeout(3000)

            # Password field
            pw_input = self._page.locator('input[type="password"]')
            pw_input.wait_for(state="visible", timeout=10000)
            pw_input.fill(password)
            self._page.locator("#passwordNext").click()
            self._page.wait_for_timeout(5000)

            # Check for 2FA prompt
            if "challenge" in self._page.url or "signin" in self._page.url:
                print("2FA required — approve on your phone or enter the code in the browser.")
                self._wait_for_user("Press Enter AFTER you've completed 2FA...")

            # Wait for redirect to NotebookLM
            self._page.wait_for_timeout(3000)
            if "notebooklm.google.com" in self._page.url:
                print("Login successful!")
                return True

            # One more check — sometimes there's a consent screen
            if "accounts.google.com" in self._page.url:
                print("Still on Google accounts page — there may be a consent prompt.")
                self._wait_for_user("Complete any prompts in the browser, then press Enter...")

            return "notebooklm.google.com" in self._page.url

        except Exception as e:
            print(f"Auto-login failed: {e}")
            print("Sign in manually in the browser window.")
            self._wait_for_user("Press Enter AFTER you've signed in...")
            return "notebooklm.google.com" in self._page.url

    def navigate_home(self) -> bool:
        self._page.goto("https://notebooklm.google.com", wait_until="domcontentloaded")
        self._page.wait_for_timeout(3000)

        if "accounts.google.com" in self._page.url:
            return self._google_login()
        return True

    def create_notebook(self, title: str, source_files: list[str | Path] | None = None) -> RunResult:
        if not self.navigate_home():
            return RunResult(False, "Not authenticated")

        try:
            self._page.locator(self._sel("create_new_button")).click()
            self._page.wait_for_timeout(2000)

            close_btn = self._page.locator(self._sel("close_dialog"))
            try:
                if close_btn.is_visible(timeout=3000):
                    close_btn.click()
                    self._page.wait_for_timeout(500)
            except Exception:
                pass

            title_el = self._page.locator(self._sel("notebook_title")).first
            title_el.click()
            self._page.keyboard.press("Control+a")
            title_el.fill(title)
            self._page.keyboard.press("Enter")
            self._page.wait_for_timeout(1000)
        except Exception as e:
            return RunResult(False, f"Failed to create notebook: {e}")

        if source_files:
            result = self.upload_sources(source_files)
            if not result.success:
                return result

        return RunResult(True, f"Notebook '{title}' created", title)

    def upload_sources(self, file_paths: list[str | Path]) -> RunResult:
        paths = [str(Path(p).resolve()) for p in file_paths if Path(p).exists()]
        missing = [str(p) for p in file_paths if not Path(p).exists()]
        if missing:
            print(f"WARNING: Skipping missing files: {missing}")
        if not paths:
            return RunResult(False, "No valid files found")

        try:
            self._page.locator(self._sel("add_source_button")).first.click()
            self._page.wait_for_timeout(1000)

            upload_btn = self._page.locator(self._sel("upload_files_button"))
            upload_btn.wait_for(state="visible", timeout=5000)

            with self._page.expect_file_chooser(timeout=10000) as fc_info:
                upload_btn.click()
            fc_info.value.set_files(paths)

            self._page.wait_for_timeout(5000 + len(paths) * 2000)
            return RunResult(True, f"Uploaded {len(paths)} files")
        except Exception as e:
            return RunResult(False, f"Upload failed: {e}")

    def run_audio_prompt(self, prompt: str, length: str = "Long") -> RunResult:
        try:
            page = self._page

            # Check if audio is already generating
            try:
                generating = page.locator("text=Generating Audio Overview")
                if generating.count() > 0 and generating.first.is_visible(timeout=1000):
                    return RunResult(True, "Audio Overview is already generating — check Studio panel")
            except Exception:
                pass

            # Click the Audio Overview button in the Studio panel
            # This is a custom component — click the whole button area
            audio_btn = page.locator("button:has-text('Audio Overview'), div[role='button']:has-text('Audio Overview')").first
            audio_btn.click()
            page.wait_for_timeout(2000)

            # Check if the customize dialog opened
            dialog = page.locator("[role='dialog']")
            dialog_visible = False
            try:
                dialog_visible = dialog.first.is_visible(timeout=3000)
            except Exception:
                pass

            if not dialog_visible:
                # Dialog didn't open — try clicking the chevron arrow next to Audio Overview
                try:
                    chevron = page.locator("button:has-text('Audio Overview') ~ button, button:near(button:has-text('Audio Overview'))").first
                    chevron.click()
                    page.wait_for_timeout(2000)
                    dialog_visible = dialog.first.is_visible(timeout=3000)
                except Exception:
                    pass

            if not dialog_visible:
                # Still no dialog — try clicking by exact coordinates from our debug
                # Audio Overview button is in the Studio panel, right side
                page.mouse.click(1150, 155)
                page.wait_for_timeout(2000)
                try:
                    dialog_visible = dialog.first.is_visible(timeout=3000)
                except Exception:
                    pass

            if not dialog_visible:
                return RunResult(False, "Audio Overview dialog did not open")

            # Dialog is open — select Long length
            if length == "Long":
                try:
                    page.get_by_text("Long", exact=True).click(timeout=3000)
                except Exception:
                    pass

            # Fill the focus/prompt textbox in the dialog
            filled = False
            for selector in ["dialog textarea", "dialog input[type='text']", "dialog [role='textbox']"]:
                try:
                    tb = page.locator(selector).last
                    if tb.is_visible(timeout=2000):
                        tb.click()
                        tb.fill(prompt[:5000])
                        filled = True
                        break
                except Exception:
                    continue

            # Click Generate button in the dialog
            gen_clicked = False
            try:
                gen = page.locator("dialog button:has-text('Generate')")
                if gen.count() > 0 and gen.first.is_visible(timeout=3000):
                    gen.first.click()
                    gen_clicked = True
            except Exception:
                pass

            if not gen_clicked:
                # Try any visible button in the dialog that looks like a submit
                try:
                    btns = page.locator("dialog button")
                    for i in range(btns.count()):
                        b = btns.nth(i)
                        if b.is_visible(timeout=500):
                            txt = (b.text_content() or "").strip().lower()
                            if txt in ("generate", "create", "submit", "ok"):
                                b.click()
                                gen_clicked = True
                                break
                except Exception:
                    pass

            if gen_clicked:
                page.wait_for_timeout(3000)
                return RunResult(True, "Audio generation started")
            else:
                page.screenshot(path="debug_audio_dialog.png")
                return RunResult(False, "Could not click Generate — check debug_audio_dialog.png")

        except Exception as e:
            return RunResult(False, f"Audio prompt failed: {e}")
        except Exception as e:
            return RunResult(False, f"Audio prompt failed: {e}")

    def run_chat_prompt(self, prompt: str) -> RunResult:
        try:
            page = self._page
            chat_input = page.locator(self._sel("chat_input")).first

            # Click the input to focus it
            chat_input.click()
            page.wait_for_timeout(500)

            # Use keyboard.type() instead of fill() — this triggers Angular change detection
            # Truncate to avoid issues with very long prompts
            text = prompt[:5000]
            page.keyboard.type(text, delay=5)
            page.wait_for_timeout(1000)

            # Wait for Submit button to become enabled
            submit = page.locator("button[aria-label='Submit']:not([disabled])")
            try:
                submit.wait_for(state="visible", timeout=10000)
                submit.click()
            except Exception:
                # Fallback: try pressing Enter
                page.keyboard.press("Enter")

            page.wait_for_timeout(15000)
            return RunResult(True, "Chat prompt submitted — response generating")
        except Exception as e:
            return RunResult(False, f"Chat prompt failed: {e}")

    def run_studio_action(self, action: str, prompt: str | None = None) -> RunResult:
        try:
            btn = self._page.locator(f"button:has-text('{action}')")
            btn.click()
            self._page.wait_for_timeout(1500)

            if prompt:
                focus = self._page.locator("textarea, [placeholder*='focus']").first
                try:
                    if focus.is_visible(timeout=3000):
                        focus.fill(prompt[:5000])
                except Exception:
                    pass

            gen = self._page.locator(self._sel("generate_button"))
            try:
                if gen.is_visible(timeout=3000):
                    gen.click()
                    self._page.wait_for_timeout(3000)
            except Exception:
                pass

            return RunResult(True, f"{action} generation started")
        except Exception as e:
            return RunResult(False, f"{action} failed: {e}")

    def _wait_for_user(self, message: str = "Press Enter when ready..."):
        """Wait using a threaded approach that doesn't kill the browser."""
        print(f"\n>>> {message}", flush=True)
        stop = threading.Event()

        def _reader():
            try:
                sys.stdin.readline()
            except EOFError:
                time.sleep(30)
            stop.set()

        t = threading.Thread(target=_reader, daemon=True)
        t.start()
        while not stop.is_set():
            time.sleep(0.5)

    def wait_and_close(self):
        """Keep browser open until user types 'q', then close."""
        print("\nBrowser is open. Type 'q' and press Enter to close it.", flush=True)
        stop = threading.Event()

        def _reader():
            try:
                for line in sys.stdin:
                    if line.strip().lower() == "q":
                        stop.set()
                        return
            except EOFError:
                time.sleep(60)
            stop.set()

        t = threading.Thread(target=_reader, daemon=True)
        t.start()
        while not stop.is_set():
            time.sleep(0.5)
        self.close()

    def close(self):
        try:
            self._context.close()
            self._pw.stop()
        except Exception:
            pass
