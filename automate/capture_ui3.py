"""Capture the image PROMPT page (after clicking Next on gallery)."""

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
    args=["--disable-blink-features=AutomationControlled", "--no-first-run", "--no-default-browser-check"],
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

# Go directly to image prompt page (Higgsfield model)
print("[1] Going to image prompt page...")
page.goto("https://higgsfield.ai/flow/image/prompt/higgsfield", wait_until="domcontentloaded", timeout=30000)
time.sleep(3)
wait_cf(page)
time.sleep(5)
page.screenshot(path=str(OUT_DIR / "ui3_image_prompt.png"), full_page=False)
print(f"  URL: {page.url}")

# Find prompt elements
print("\n  Prompt input elements:")
for label, sel in [
    ("textarea", "textarea"),
    ("contenteditable", '[contenteditable="true"]'),
    ("role=textbox", '[role="textbox"]'),
    ("data-lexical-editor", '[data-lexical-editor="true"]'),
    ("data-placeholder", '[data-placeholder]'),
    ("ProseMirror", '.ProseMirror'),
]:
    els = page.locator(sel).all()
    if els:
        print(f"  {label}: {len(els)}")
        for i, el in enumerate(els[:3]):
            try:
                visible = el.is_visible()
                bb = el.bounding_box() if visible else None
                html = el.evaluate("e => e.outerHTML.substring(0, 300)")
                print(f"    [{i}] visible={visible} box={bb}")
                print(f"         {html}")
            except Exception as ex:
                print(f"    [{i}] error: {ex}")

# Find key buttons
print("\n  Key buttons/links:")
for keyword in ["Generate", "Create", "9:16", "16:9", "1:1", "Portrait", "Landscape", "Aspect", "Ratio", "Next"]:
    for tag_sel in [f'button:has-text("{keyword}")', f'a:has-text("{keyword}")', f'[aria-label*="{keyword}" i]']:
        els = page.locator(tag_sel).all()
        if els:
            for el in els[:2]:
                try:
                    visible = el.is_visible()
                    text = el.inner_text()[:80] if visible else "(hidden)"
                    html = el.evaluate("e => e.outerHTML.substring(0, 200)")
                    print(f"  '{keyword}' via {tag_sel}: visible={visible} text={text!r}")
                    print(f"    {html}")
                except Exception:
                    pass

# Search HTML for aspect ratio and prompt sections
html = page.content()
for marker in ["contenteditable", "9:16", "aspect", "ratio", "generate", "prompt"]:
    idx = html.lower().find(marker)
    if idx >= 0:
        snippet = html[max(0, idx-80):idx+150]
        print(f"\n  HTML '{marker}' at {idx}:")
        print(f"    ...{snippet}...")

with open(OUT_DIR / "ui3_image_prompt.html", "w") as f:
    f.write(html)

print("\n[DONE]")
browser.close()
pw.stop()
