"""Quick test: launch Brave, bypass Cloudflare, log in, capture UI."""

import sys
import time
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
logging.basicConfig(level=logging.INFO, format="%(message)s")

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

AUTOMATE_DIR = Path(__file__).resolve().parent
BROWSER_STATE_DIR = AUTOMATE_DIR / "browser_state"
OUT_DIR = AUTOMATE_DIR / "recon_output"
OUT_DIR.mkdir(exist_ok=True)
BROWSER_STATE_DIR.mkdir(parents=True, exist_ok=True)

BRAVE_PATH = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
EMAIL = sys.argv[1] if len(sys.argv) > 1 else ""
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else ""


def wait_cloudflare(page, timeout=30):
    """Wait for Cloudflare 'Just a moment...' to resolve."""
    start = time.time()
    while time.time() - start < timeout:
        title = page.title()
        print(f"    Page title: {title}")
        if "just a moment" not in title.lower():
            return True
        time.sleep(2)
    return False


pw = sync_playwright().start()
browser = pw.chromium.launch_persistent_context(
    user_data_dir=str(BROWSER_STATE_DIR),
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

# Step 1: Homepage
print("[1] Navigating to higgsfield.ai...")
page.goto("https://higgsfield.ai", wait_until="domcontentloaded", timeout=30000)
time.sleep(3)
wait_cloudflare(page)
page.screenshot(path=str(OUT_DIR / "brave_01_homepage.png"))
print(f"    URL: {page.url}")

# Step 2: Check logged in
login_visible = False
for sel in ['text="Login"', 'a[href*="sign-in"]']:
    try:
        if page.locator(sel).first.is_visible(timeout=2000):
            login_visible = True
            break
    except Exception:
        pass

if login_visible and EMAIL:
    # Step 3: Navigate to login
    print("[2] Clicking Login...")
    page.locator('text="Login"').first.click()
    time.sleep(3)
    wait_cloudflare(page)
    time.sleep(2)
    page.screenshot(path=str(OUT_DIR / "brave_02_login_page.png"))
    print(f"    Login page URL: {page.url}")

    # Dump all input fields for debugging
    inputs = page.locator("input").all()
    print(f"    Found {len(inputs)} input fields:")
    for i, inp in enumerate(inputs):
        try:
            attrs = {
                "type": inp.get_attribute("type"),
                "name": inp.get_attribute("name"),
                "placeholder": inp.get_attribute("placeholder"),
                "id": inp.get_attribute("id"),
            }
            print(f"      [{i}] {attrs}")
        except Exception:
            pass

    # Step 4: Enter credentials
    print("[3] Entering credentials...")
    for sel in [
        'input[type="email"]', 'input[name="email"]', 'input[name="identifier"]',
        'input[placeholder*="email" i]', 'input[type="text"]',
    ]:
        try:
            el = page.locator(sel).first
            if el.is_visible(timeout=2000):
                el.fill(EMAIL)
                print(f"    Email entered via: {sel}")
                break
        except Exception:
            continue

    for sel in ['input[type="password"]', 'input[name="password"]']:
        try:
            el = page.locator(sel).first
            if el.is_visible(timeout=2000):
                el.fill(PASSWORD)
                print("    Password entered")
                break
        except Exception:
            continue

    page.screenshot(path=str(OUT_DIR / "brave_03_creds_entered.png"))

    # Step 5: Submit
    print("[4] Submitting...")
    for sel in ['button[type="submit"]', 'button:has-text("Log in")', 'button:has-text("Sign in")', 'button:has-text("Continue")']:
        try:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=2000) and btn.is_enabled():
                btn.click()
                print(f"    Clicked: {sel}")
                break
        except Exception:
            continue

    time.sleep(8)
    wait_cloudflare(page)
    time.sleep(3)
    page.screenshot(path=str(OUT_DIR / "brave_04_after_login.png"))
    print(f"    After login URL: {page.url}")
else:
    print("  Appears already logged in (or no login button found)")

# Step 6: Image gen page
print("[5] Navigating to image generation...")
page.goto("https://higgsfield.ai/flow/image", wait_until="domcontentloaded", timeout=30000)
time.sleep(3)
cf_passed = wait_cloudflare(page)
time.sleep(3)
page.screenshot(path=str(OUT_DIR / "brave_05_image_gen.png"))
print(f"    Image gen URL: {page.url} — CF passed: {cf_passed}")

# Dump key UI elements
print("    Looking for UI elements...")
for label, sel in [
    ("textareas", "textarea"),
    ("buttons", "button"),
    ("inputs", "input"),
    ("file inputs", 'input[type="file"]'),
]:
    count = page.locator(sel).count()
    print(f"      {label}: {count}")

# Save full HTML
with open(OUT_DIR / "brave_05_image_gen.html", "w") as f:
    f.write(page.content())

# Step 7: Video gen page
print("[6] Navigating to video generation...")
page.goto("https://higgsfield.ai/flow/video", wait_until="domcontentloaded", timeout=30000)
time.sleep(3)
cf_passed = wait_cloudflare(page)
time.sleep(3)
page.screenshot(path=str(OUT_DIR / "brave_06_video_gen.png"))
print(f"    Video gen URL: {page.url} — CF passed: {cf_passed}")

with open(OUT_DIR / "brave_06_video_gen.html", "w") as f:
    f.write(page.content())

print("\n[DONE] Screenshots saved to automate/recon_output/")
time.sleep(3)
browser.close()
pw.stop()
