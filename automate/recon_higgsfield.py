"""Recon script: open Higgsfield, log in, capture UI structure for selector tuning."""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from playwright.sync_api import sync_playwright

BROWSER_STATE_DIR = Path(__file__).resolve().parent / "browser_state"
EMAIL = sys.argv[1] if len(sys.argv) > 1 else ""
PASSWORD = sys.argv[2] if len(sys.argv) > 2 else ""

OUT_DIR = Path(__file__).resolve().parent / "recon_output"
OUT_DIR.mkdir(exist_ok=True)


def run():
    pw = sync_playwright().start()
    BROWSER_STATE_DIR.mkdir(parents=True, exist_ok=True)

    browser = pw.chromium.launch_persistent_context(
        user_data_dir=str(BROWSER_STATE_DIR),
        headless=False,
        viewport={"width": 1280, "height": 900},
        slow_mo=500,
    )
    page = browser.pages[0] if browser.pages else browser.new_page()

    # Step 1: Go to Higgsfield
    print("[1] Navigating to higgsfield.ai...")
    page.goto("https://higgsfield.ai", wait_until="domcontentloaded", timeout=30000)
    time.sleep(4)
    page.screenshot(path=str(OUT_DIR / "01_homepage.png"), full_page=False)
    with open(OUT_DIR / "01_homepage.html", "w") as f:
        f.write(page.content())
    print(f"    URL: {page.url}")

    # Step 2: Check if already logged in
    logged_in = False
    try:
        # Look for common logged-in indicators
        for text in ["Create", "credits", "Dashboard", "Generate"]:
            if page.locator(f'text="{text}"').first.is_visible(timeout=2000):
                print(f"    Found '{text}' — appears logged in")
                logged_in = True
                break
    except Exception:
        pass

    if not logged_in and EMAIL and PASSWORD:
        # Step 3: Find and click login/sign-in
        print("[2] Looking for login button...")
        login_clicked = False
        for sel in [
            'text="Log in"', 'text="Sign in"', 'text="Login"',
            'a[href*="login"]', 'a[href*="sign-in"]', 'a[href*="signin"]',
            'button:has-text("Log in")', 'button:has-text("Sign in")',
        ]:
            try:
                el = page.locator(sel).first
                if el.is_visible(timeout=1500):
                    print(f"    Clicking: {sel}")
                    el.click()
                    login_clicked = True
                    break
            except Exception:
                continue

        if not login_clicked:
            # Maybe we're already on the login page, or try navigating directly
            print("    No login button found, trying direct navigation...")
            for url in [
                "https://higgsfield.ai/login",
                "https://higgsfield.ai/sign-in",
                "https://higgsfield.ai/signin",
                "https://cloud.higgsfield.ai/login",
                "https://cloud.higgsfield.ai/sign-in",
            ]:
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=10000)
                    time.sleep(2)
                    if "404" not in page.title().lower() and "not found" not in page.content().lower()[:500]:
                        print(f"    Landed on: {page.url}")
                        break
                except Exception:
                    continue

        time.sleep(3)
        page.screenshot(path=str(OUT_DIR / "02_login_page.png"), full_page=False)
        with open(OUT_DIR / "02_login_page.html", "w") as f:
            f.write(page.content())
        print(f"    Login page URL: {page.url}")

        # Step 4: Enter credentials
        print("[3] Entering credentials...")
        email_entered = False
        for sel in [
            'input[type="email"]', 'input[name="email"]',
            'input[placeholder*="email" i]', 'input[name="identifier"]',
            'input[type="text"]',
        ]:
            try:
                el = page.locator(sel).first
                if el.is_visible(timeout=2000):
                    el.fill(EMAIL)
                    print(f"    Email entered via: {sel}")
                    email_entered = True
                    break
            except Exception:
                continue

        if not email_entered:
            # Maybe it's a "Continue with email" button first
            for sel in ['text="Continue with email"', 'text="Email"', 'button:has-text("Email")']:
                try:
                    el = page.locator(sel).first
                    if el.is_visible(timeout=1500):
                        el.click()
                        time.sleep(2)
                        page.locator('input[type="email"], input[name="email"], input[type="text"]').first.fill(EMAIL)
                        email_entered = True
                        print(f"    Email entered after clicking: {sel}")
                        break
                except Exception:
                    continue

        # Password
        pw_entered = False
        for sel in ['input[type="password"]', 'input[name="password"]', 'input[placeholder*="password" i]']:
            try:
                el = page.locator(sel).first
                if el.is_visible(timeout=2000):
                    el.fill(PASSWORD)
                    print(f"    Password entered via: {sel}")
                    pw_entered = True
                    break
            except Exception:
                continue

        time.sleep(1)
        page.screenshot(path=str(OUT_DIR / "03_credentials_entered.png"), full_page=False)

        # Step 5: Submit login
        print("[4] Submitting login...")
        for sel in [
            'button[type="submit"]',
            'button:has-text("Log in")', 'button:has-text("Sign in")',
            'button:has-text("Continue")', 'button:has-text("Submit")',
        ]:
            try:
                btn = page.locator(sel).first
                if btn.is_visible(timeout=2000) and btn.is_enabled():
                    btn.click()
                    print(f"    Clicked submit: {sel}")
                    break
            except Exception:
                continue

        time.sleep(5)
        page.screenshot(path=str(OUT_DIR / "04_after_login.png"), full_page=False)
        with open(OUT_DIR / "04_after_login.html", "w") as f:
            f.write(page.content())
        print(f"    After login URL: {page.url}")

    # Step 6: Navigate to image generation page
    print("[5] Navigating to image generation...")
    for url in [
        "https://higgsfield.ai/flow/image",
        "https://higgsfield.ai/image",
        "https://higgsfield.ai/create/image",
        "https://higgsfield.ai/generate",
    ]:
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=15000)
            time.sleep(3)
            title = page.title()
            if "404" not in title.lower():
                print(f"    Image gen page: {page.url} — title: {title}")
                page.screenshot(path=str(OUT_DIR / "05_image_gen.png"), full_page=False)
                with open(OUT_DIR / "05_image_gen.html", "w") as f:
                    f.write(page.content())
                break
        except Exception:
            continue

    # Step 7: Navigate to video generation page
    print("[6] Navigating to video generation...")
    for url in [
        "https://higgsfield.ai/flow/video",
        "https://higgsfield.ai/video",
        "https://higgsfield.ai/create/video",
    ]:
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=15000)
            time.sleep(3)
            title = page.title()
            if "404" not in title.lower():
                print(f"    Video gen page: {page.url} — title: {title}")
                page.screenshot(path=str(OUT_DIR / "06_video_gen.png"), full_page=False)
                with open(OUT_DIR / "06_video_gen.html", "w") as f:
                    f.write(page.content())
                break
        except Exception:
            continue

    print("\n[DONE] Screenshots and HTML saved to automate/recon_output/")
    print("       Review them to refine CSS selectors in higgsfield_gen.py")

    # Keep browser open for 5 sec so user can see
    time.sleep(5)
    browser.close()
    pw.stop()


if __name__ == "__main__":
    run()
