"""Deep UI capture: click into creation views and find prompt input elements."""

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


# ── IMAGE GENERATION ──
print("=" * 60)
print("[1] IMAGE GENERATION — finding Create Image form")
print("=" * 60)

page.goto("https://higgsfield.ai/flow/image", wait_until="domcontentloaded", timeout=30000)
time.sleep(3)
wait_cf(page)
time.sleep(3)

# Click "Create Image"
for sel in ['text="Create Image"', 'a:has-text("Create Image")', 'button:has-text("Create Image")']:
    try:
        el = page.locator(sel).first
        if el.is_visible(timeout=2000):
            el.click()
            print(f"  Clicked: {sel}")
            break
    except Exception:
        continue

time.sleep(5)
page.screenshot(path=str(OUT_DIR / "ui2_image_create.png"), full_page=False)
print(f"  URL: {page.url}")

# Now find the prompt input
print("\n  Looking for prompt input elements...")
for label, sel in [
    ("textarea", "textarea"),
    ("contenteditable", '[contenteditable="true"]'),
    ("role=textbox", '[role="textbox"]'),
    ("div.prompt", '[class*="prompt"]'),
    ("div.input", '[class*="input"]'),
    ("p tags in editable", '[contenteditable] p'),
    ("placeholder-like", '[data-placeholder]'),
    ("ProseMirror", '.ProseMirror'),
    ("tiptap", '.tiptap'),
]:
    els = page.locator(sel).all()
    if els:
        print(f"  {label}: {len(els)}")
        for i, el in enumerate(els[:3]):
            try:
                visible = el.is_visible()
                bb = el.bounding_box() if visible else None
                html = el.evaluate("e => e.outerHTML.substring(0, 200)")
                print(f"    [{i}] visible={visible} box={bb}")
                print(f"         {html}")
            except Exception as ex:
                print(f"    [{i}] error: {ex}")

# Look at all buttons for Generate/aspect ratio
print("\n  Buttons containing key words:")
for keyword in ["Generate", "Create", "9:16", "16:9", "1:1", "Aspect", "Ratio", "Portrait"]:
    btns = page.locator(f'button:has-text("{keyword}")').all()
    if btns:
        for btn in btns[:2]:
            try:
                visible = btn.is_visible()
                text = btn.inner_text()[:80]
                html = btn.evaluate("e => e.outerHTML.substring(0, 200)")
                print(f"  '{keyword}': visible={visible} text={text!r}")
                print(f"    {html}")
            except Exception:
                pass

# Dump a snippet of the page for prompt area detection
print("\n  Page HTML snippet (searching for prompt/input area)...")
html_content = page.content()
for marker in ["prompt", "textarea", "contenteditable", "placeholder", "describe", "ProseMirror", "tiptap"]:
    idx = html_content.lower().find(marker)
    if idx >= 0:
        snippet = html_content[max(0, idx-100):idx+200]
        print(f"\n  Found '{marker}' at pos {idx}:")
        print(f"    ...{snippet}...")

with open(OUT_DIR / "ui2_image_create.html", "w") as f:
    f.write(html_content)


# ── VIDEO GENERATION ──
print("\n" + "=" * 60)
print("[2] VIDEO GENERATION — finding prompt input")
print("=" * 60)

page.goto("https://higgsfield.ai/create/video", wait_until="domcontentloaded", timeout=30000)
time.sleep(3)
wait_cf(page)
time.sleep(5)
page.screenshot(path=str(OUT_DIR / "ui2_video_create.png"), full_page=False)
print(f"  URL: {page.url}")

print("\n  Looking for prompt input elements...")
for label, sel in [
    ("textarea", "textarea"),
    ("contenteditable", '[contenteditable="true"]'),
    ("role=textbox", '[role="textbox"]'),
    ("div.prompt", '[class*="prompt"]'),
    ("ProseMirror", '.ProseMirror'),
    ("tiptap", '.tiptap'),
    ("data-placeholder", '[data-placeholder]'),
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

# Find generate button and aspect ratio
print("\n  Key buttons:")
for keyword in ["Generate", "9:16", "16:9", "1:1", "Upload"]:
    btns = page.locator(f'button:has-text("{keyword}")').all()
    if btns:
        for btn in btns[:2]:
            try:
                visible = btn.is_visible()
                text = btn.inner_text()[:80]
                html = btn.evaluate("e => e.outerHTML.substring(0, 200)")
                print(f"  '{keyword}': visible={visible} text={text!r}")
                print(f"    {html}")
            except Exception:
                pass

# File inputs for upload
file_inputs = page.locator('input[type="file"]').all()
print(f"\n  File inputs: {len(file_inputs)}")
for i, fi in enumerate(file_inputs):
    try:
        accept = fi.get_attribute("accept")
        html = fi.evaluate("e => e.outerHTML")
        print(f"    [{i}] accept={accept} html={html[:200]}")
    except Exception as ex:
        print(f"    [{i}] error: {ex}")

# Search for prompt in HTML
html_content = page.content()
for marker in ["prompt", "textarea", "contenteditable", "placeholder", "describe", "ProseMirror"]:
    idx = html_content.lower().find(marker)
    if idx >= 0:
        snippet = html_content[max(0, idx-100):idx+200]
        print(f"\n  Found '{marker}' at pos {idx}:")
        print(f"    ...{snippet}...")

with open(OUT_DIR / "ui2_video_create.html", "w") as f:
    f.write(html_content)

print("\n[DONE]")
browser.close()
pw.stop()
