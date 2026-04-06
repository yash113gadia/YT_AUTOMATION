"""Capture UI structure of image/video gen pages after login."""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth

AUTOMATE_DIR = Path(__file__).resolve().parent
OUT_DIR = AUTOMATE_DIR / "recon_output"
OUT_DIR.mkdir(exist_ok=True)

BRAVE_PATH = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
BRAVE_PROFILE = Path("/Users/squanchy/Library/Application Support/BraveSoftware/Brave-Browser")

pw = sync_playwright().start()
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


def wait_cf(pg, t=30):
    start = time.time()
    while time.time() - start < t:
        if "just a moment" not in pg.title().lower():
            return True
        time.sleep(2)
    return False


# Image gen page
print("[1] Image generation page...")
page.goto("https://higgsfield.ai/flow/image", wait_until="domcontentloaded", timeout=30000)
time.sleep(3)
wait_cf(page)
time.sleep(5)
page.screenshot(path=str(OUT_DIR / "ui_image_gen.png"), full_page=False)
with open(OUT_DIR / "ui_image_gen.html", "w") as f:
    f.write(page.content())
print(f"  URL: {page.url}")
print(f"  Title: {page.title()}")

# Dump UI elements
for label, sel in [
    ("textareas", "textarea"),
    ("buttons with text", "button"),
    ("inputs", "input"),
    ("file inputs", 'input[type="file"]'),
    ("contenteditable", '[contenteditable="true"]'),
    ("role=textbox", '[role="textbox"]'),
]:
    els = page.locator(sel).all()
    print(f"  {label}: {len(els)}")
    for i, el in enumerate(els[:5]):
        try:
            tag = el.evaluate("e => e.tagName")
            text = el.inner_text()[:60] if el.is_visible() else "(hidden)"
            attrs = el.evaluate("e => JSON.stringify({type:e.type,name:e.name,placeholder:e.placeholder,class:e.className.substring(0,80)})")
            print(f"    [{i}] <{tag}> text={text!r} attrs={attrs}")
        except Exception as ex:
            print(f"    [{i}] error: {ex}")

# Video gen page
print("\n[2] Video generation page...")
page.goto("https://higgsfield.ai/flow/video", wait_until="domcontentloaded", timeout=30000)
time.sleep(3)
wait_cf(page)
time.sleep(5)
page.screenshot(path=str(OUT_DIR / "ui_video_gen.png"), full_page=False)
with open(OUT_DIR / "ui_video_gen.html", "w") as f:
    f.write(page.content())
print(f"  URL: {page.url}")
print(f"  Title: {page.title()}")

for label, sel in [
    ("textareas", "textarea"),
    ("buttons with text", "button"),
    ("inputs", "input"),
    ("file inputs", 'input[type="file"]'),
]:
    els = page.locator(sel).all()
    print(f"  {label}: {len(els)}")
    for i, el in enumerate(els[:5]):
        try:
            tag = el.evaluate("e => e.tagName")
            text = el.inner_text()[:60] if el.is_visible() else "(hidden)"
            attrs = el.evaluate("e => JSON.stringify({type:e.type,name:e.name,placeholder:e.placeholder,class:e.className.substring(0,80)})")
            print(f"    [{i}] <{tag}> text={text!r} attrs={attrs}")
        except Exception as ex:
            print(f"    [{i}] error: {ex}")

print("\n[DONE]")
browser.close()
pw.stop()
