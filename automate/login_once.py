"""Opens Brave using your REAL profile (with your Google session already active).

IMPORTANT: Close ALL Brave windows before running this!
Two apps can't share the same profile simultaneously.

After login, cookies are copied to browser_state/ for future pipeline runs.
"""

import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

AUTOMATE_DIR = Path(__file__).resolve().parent
BROWSER_STATE_DIR = AUTOMATE_DIR / "browser_state"

BRAVE_PATH = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
BRAVE_PROFILE = Path("/Users/squanchy/Library/Application Support/BraveSoftware/Brave-Browser")

print("=" * 60)
print("HIGGSFIELD LOGIN — Using your real Brave profile")
print("=" * 60)
print()
print("IMPORTANT: Make sure ALL Brave windows are closed!")
print()
print("Opening Brave with your existing profile...")

pw = sync_playwright().start()

# Use the real Brave profile so Google login is already available
browser = pw.chromium.launch_persistent_context(
    user_data_dir=str(BRAVE_PROFILE),
    executable_path=BRAVE_PATH,
    headless=False,
    viewport={"width": 1280, "height": 900},
    slow_mo=200,
    args=[
        "--disable-blink-features=AutomationControlled",
        "--no-first-run",
        "--no-default-browser-check",
    ],
)

page = browser.pages[0] if browser.pages else browser.new_page()
Stealth(navigator_platform_override="MacIntel").apply_stealth_sync(page)

page.goto("https://higgsfield.ai", wait_until="domcontentloaded", timeout=30000)
time.sleep(5)

print("Brave is open with Higgsfield. Log in if needed.")
print("Browser stays open — keeping alive...")
print()

# Stay alive until killed
try:
    while True:
        time.sleep(10)
except KeyboardInterrupt:
    pass
finally:
    # Save cookies to our own browser_state for future pipeline runs
    try:
        BROWSER_STATE_DIR.mkdir(parents=True, exist_ok=True)
        cookies = browser.cookies()
        hf_cookies = [c for c in cookies if "higgsfield" in c.get("domain", "")]
        cookies_file = BROWSER_STATE_DIR / "cookies.json"
        cookies_file.write_text(json.dumps(cookies, indent=2))
        print(f"\nSaved {len(cookies)} cookies ({len(hf_cookies)} from higgsfield)")
    except Exception as e:
        print(f"\nCould not save cookies: {e}")

    browser.close()
    pw.stop()
    print("Done.")
