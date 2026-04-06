"""Generate images and videos via Higgsfield AI using Playwright browser automation.

Uses Brave Browser with your real profile to bypass Cloudflare and Google OAuth.
IMPORTANT: Close all Brave windows before running — can't share profile.

Requires: pip install playwright playwright-stealth
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from config import (
    HIGGSFIELD_ASPECT_RATIO,
    API_CALL_DELAY,
    API_MAX_RETRIES,
    AUTOMATE_DIR,
    project_path,
    clips_dir,
)
from prompt_parser import ProjectData

log = logging.getLogger(__name__)

# ── Browser config ────────────────────────────────────────────────────────
BRAVE_PATH = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
BRAVE_PROFILE = Path("/Users/squanchy/Library/Application Support/BraveSoftware/Brave-Browser")

# Higgsfield URLs (confirmed from UI recon)
IMAGE_GEN_URL = "https://higgsfield.ai/image/soul"
VIDEO_GEN_URL = "https://higgsfield.ai/create/video"

# Cloudflare wait
CF_MAX_WAIT = 30


def _ensure_deps():
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
        from playwright_stealth import Stealth  # noqa: F401
    except ImportError as e:
        raise RuntimeError(f"Missing dependency: {e}\nRun: pip install playwright playwright-stealth")


def _launch_browser(headless: bool = False):
    """Launch Brave with user's real profile."""
    from playwright.sync_api import sync_playwright

    pw = sync_playwright().start()

    executable = BRAVE_PATH if Path(BRAVE_PATH).exists() else None
    user_data = str(BRAVE_PROFILE) if BRAVE_PROFILE.exists() else str(AUTOMATE_DIR / "browser_state")

    if executable:
        log.info("  Using Brave Browser with real profile")
    else:
        log.warning("  Brave not found, falling back to Chromium")

    browser = pw.chromium.launch_persistent_context(
        user_data_dir=user_data,
        executable_path=executable,
        headless=headless,
        viewport={"width": 1280, "height": 900},
        slow_mo=200,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--no-default-browser-check",
        ],
    )
    return pw, browser


def _apply_stealth(page):
    try:
        from playwright_stealth import Stealth
        Stealth(navigator_platform_override="MacIntel").apply_stealth_sync(page)
    except Exception as e:
        log.warning("  Could not apply stealth: %s", e)


def _wait_for_cloudflare(page, timeout: int = CF_MAX_WAIT):
    """Wait for Cloudflare 'Just a moment...' to resolve."""
    start = time.time()
    while time.time() - start < timeout:
        if "just a moment" not in page.title().lower():
            return True
        time.sleep(2)
    log.warning("  Cloudflare challenge did not resolve after %ds", timeout)
    return False


def _nav(page, url: str):
    """Navigate and wait for Cloudflare."""
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    time.sleep(2)
    _wait_for_cloudflare(page)
    time.sleep(2)


def _is_logged_in(page) -> bool:
    """Check login state by looking for Generate button or avatar."""
    for sel in ['button[type="submit"]:has-text("Generate")', '[class*="avatar"]']:
        try:
            if page.locator(sel).first.is_visible(timeout=2000):
                return True
        except Exception:
            pass
    return False


# ── Lexical editor helpers ────────────────────────────────────────────────
# Higgsfield uses Lexical (not <textarea>), so we use keyboard input.


def _fill_lexical_editor(page, selector: str, text: str) -> bool:
    """Click a Lexical contenteditable div, clear it, and type text."""
    try:
        editor = page.locator(selector).first
        if not editor.is_visible(timeout=3000):
            return False

        editor.click()
        time.sleep(0.5)

        # Select all and delete existing content
        page.keyboard.press("Meta+a")
        time.sleep(0.2)
        page.keyboard.press("Backspace")
        time.sleep(0.3)

        # Type the new prompt
        page.keyboard.insert_text(text)
        time.sleep(0.5)
        return True
    except Exception as e:
        log.error("  Failed to fill editor: %s", e)
        return False


# ── Image generation ──────────────────────────────────────────────────────

PROMPT_EDITOR_SEL = 'div[data-lexical-editor="true"][contenteditable="true"]'
GENERATE_BTN_SEL = 'button[type="submit"]:has-text("Generate")'


def _set_image_aspect_ratio(page, ratio: str = "9:16"):
    """Set aspect ratio via the hidden <select> in .aspect-ratio-select."""
    try:
        select = page.locator('.aspect-ratio-select select').first
        if select.count() > 0:
            page.evaluate(f'''
                const sel = document.querySelector('.aspect-ratio-select select');
                if (sel) {{
                    const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
                        window.HTMLSelectElement.prototype, 'value'
                    ).set;
                    nativeInputValueSetter.call(sel, '{ratio}');
                    sel.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            ''')
            log.info("  Set image aspect ratio to %s", ratio)
            time.sleep(1)
            return

        # Fallback: click ratio buttons
        for sel_text in [f'button:has-text("{ratio}")', f'text="{ratio}"']:
            try:
                el = page.locator(sel_text).first
                if el.is_visible(timeout=1500):
                    el.click()
                    log.info("  Set aspect ratio to %s (button click)", ratio)
                    time.sleep(1)
                    return
            except Exception:
                continue

        log.warning("  Could not set image aspect ratio")
    except Exception as e:
        log.warning("  Aspect ratio error: %s", e)


def _generate_single_image(page, prompt: str, ratio: str, dest: Path) -> bool:
    """Navigate to image gen, enter prompt, generate, download."""
    _nav(page, IMAGE_GEN_URL)
    time.sleep(2)

    # Set aspect ratio
    _set_image_aspect_ratio(page, ratio)

    # Enter prompt in Lexical editor
    if not _fill_lexical_editor(page, PROMPT_EDITOR_SEL, prompt):
        log.error("  Could not enter prompt")
        page.screenshot(path=str(AUTOMATE_DIR / "debug_img_prompt_fail.png"))
        return False

    log.info("  Prompt entered (%d chars)", len(prompt))

    # Click Generate
    try:
        btn = page.locator(GENERATE_BTN_SEL).first
        btn.click()
        log.info("  Clicked Generate")
    except Exception as e:
        log.error("  Could not click Generate: %s", e)
        page.screenshot(path=str(AUTOMATE_DIR / "debug_img_gen_btn_fail.png"))
        return False

    # Wait for generation
    if not _wait_for_image_result(page, timeout=180):
        return False

    # Download result
    return _download_image(page, dest)


def _wait_for_image_result(page, timeout: int = 180) -> bool:
    """Wait for image generation to complete."""
    log.info("  Waiting for generation (timeout: %ds)...", timeout)
    start = time.time()

    while time.time() - start < timeout:
        try:
            # Check for new result images (cdn URLs, blob URLs)
            for sel in [
                'img[src*="cdn.higgsfield"]',
                'img[src*="storage.googleapis"]',
                'img[src*="blob:"]',
                '[class*="result"] img',
                '[class*="generated"] img',
            ]:
                imgs = page.locator(sel)
                if imgs.count() > 0:
                    # Verify at least one is reasonably sized (not a thumbnail)
                    for i in range(imgs.count()):
                        bb = imgs.nth(i).bounding_box()
                        if bb and bb['width'] > 200 and bb['height'] > 200:
                            log.info("  Generation complete!")
                            time.sleep(3)
                            return True

            # Check for "Download" button appearing (signals completion)
            try:
                if page.locator('button:has-text("Download")').first.is_visible(timeout=500):
                    log.info("  Generation complete (download button appeared)")
                    time.sleep(2)
                    return True
            except Exception:
                pass

        except Exception:
            pass

        time.sleep(3)

    log.warning("  Generation timed out after %ds", timeout)
    page.screenshot(path=str(AUTOMATE_DIR / "debug_img_timeout.png"))
    return False


def _download_image(page, dest: Path) -> bool:
    """Download the generated image."""
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Strategy 1: Click download button
    try:
        dl_btn = page.locator('button:has-text("Download")').first
        if dl_btn.is_visible(timeout=3000):
            with page.expect_download(timeout=30000) as dl_info:
                dl_btn.click()
            dl_info.value.save_as(str(dest))
            log.info("  Downloaded: %s", dest.name)
            return True
    except Exception:
        pass

    # Strategy 2: Get image src from CDN
    for sel in [
        'img[src*="cdn.higgsfield"]',
        'img[src*="storage.googleapis"]',
    ]:
        try:
            img = page.locator(sel).first
            if img.is_visible(timeout=2000):
                bb = img.bounding_box()
                if bb and bb['width'] > 200:
                    src = img.get_attribute("src")
                    if src and src.startswith("http"):
                        import urllib.request
                        urllib.request.urlretrieve(src, str(dest))
                        log.info("  Downloaded from CDN: %s", dest.name)
                        return True
        except Exception:
            continue

    # Strategy 3: Screenshot the result image
    for sel in ['img[src*="cdn"]', 'img[src*="storage"]', '[class*="result"] img']:
        try:
            img = page.locator(sel).first
            if img.is_visible(timeout=1000):
                bb = img.bounding_box()
                if bb and bb['width'] > 200:
                    img.screenshot(path=str(dest))
                    log.info("  Screenshot saved: %s", dest.name)
                    return True
        except Exception:
            continue

    log.error("  Could not download image")
    page.screenshot(path=str(AUTOMATE_DIR / "debug_img_dl_fail.png"))
    return False


# ── Video generation ──────────────────────────────────────────────────────


def _set_video_aspect_ratio(page, ratio: str = "9:16"):
    """Set video aspect ratio via the ratio dropdown."""
    try:
        # Click the current ratio button to open dropdown
        ratio_btn = page.locator('button[aria-label="Ratio"]').first
        if ratio_btn.is_visible(timeout=2000):
            current = ratio_btn.inner_text().strip()
            if current == ratio:
                log.info("  Video ratio already %s", ratio)
                return

            ratio_btn.click()
            time.sleep(1)

            # Select the target ratio from listbox
            option = page.locator(f'[role="option"]:has-text("{ratio}")').first
            if option.is_visible(timeout=2000):
                option.click()
                log.info("  Set video ratio to %s", ratio)
                time.sleep(1)
                return

        # Fallback: try direct button click
        btn = page.locator(f'button:has-text("{ratio}")').first
        if btn.is_visible(timeout=1500):
            btn.click()
            log.info("  Set video ratio to %s (button)", ratio)
            time.sleep(1)
            return

        log.warning("  Could not set video aspect ratio")
    except Exception as e:
        log.warning("  Video ratio error: %s", e)


def _upload_source_image(page, image_path: Path) -> bool:
    """Upload source image via hidden file input."""
    try:
        file_input = page.locator('input[type="file"].file-input').first
        file_input.set_input_files(str(image_path))
        log.info("  Uploaded: %s", image_path.name)
        time.sleep(3)
        return True
    except Exception as e:
        log.error("  Upload failed: %s", e)
        page.screenshot(path=str(AUTOMATE_DIR / "debug_vid_upload_fail.png"))
        return False


def _generate_single_video(page, image_path: Path, prompt: str, ratio: str, dest: Path) -> bool:
    """Navigate to video gen, upload image, enter prompt, generate, download."""
    _nav(page, VIDEO_GEN_URL)
    time.sleep(2)

    # Upload source image
    if not _upload_source_image(page, image_path):
        return False

    # Set aspect ratio
    _set_video_aspect_ratio(page, ratio)

    # Enter prompt in Lexical editor
    if not _fill_lexical_editor(page, PROMPT_EDITOR_SEL, prompt):
        log.error("  Could not enter video prompt")
        page.screenshot(path=str(AUTOMATE_DIR / "debug_vid_prompt_fail.png"))
        return False

    log.info("  Video prompt entered (%d chars)", len(prompt))

    # Click Generate
    try:
        btn = page.locator(GENERATE_BTN_SEL).first
        btn.click()
        log.info("  Clicked Generate")
    except Exception as e:
        log.error("  Could not click Generate: %s", e)
        return False

    # Wait for video generation (longer timeout — videos take more time)
    if not _wait_for_video_result(page, timeout=300):
        return False

    return _download_video(page, dest)


def _wait_for_video_result(page, timeout: int = 300) -> bool:
    """Wait for video generation to complete."""
    log.info("  Waiting for video generation (timeout: %ds)...", timeout)
    start = time.time()

    while time.time() - start < timeout:
        try:
            # Check for video element or download button
            if page.locator('video source, video[src]').count() > 0:
                log.info("  Video generation complete!")
                time.sleep(3)
                return True

            if page.locator('button:has-text("Download")').first.is_visible(timeout=500):
                log.info("  Video complete (download button)")
                time.sleep(2)
                return True

        except Exception:
            pass

        time.sleep(5)

    log.warning("  Video generation timed out after %ds", timeout)
    page.screenshot(path=str(AUTOMATE_DIR / "debug_vid_timeout.png"))
    return False


def _download_video(page, dest: Path) -> bool:
    """Download the generated video."""
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Download button
    try:
        dl_btn = page.locator('button:has-text("Download")').first
        if dl_btn.is_visible(timeout=3000):
            with page.expect_download(timeout=60000) as dl_info:
                dl_btn.click()
            dl_info.value.save_as(str(dest))
            log.info("  Downloaded video: %s", dest.name)
            return True
    except Exception:
        pass

    # Video src fallback
    for sel in ['video source', 'video[src]']:
        try:
            el = page.locator(sel).first
            src = el.get_attribute("src") or ""
            if src.startswith("http"):
                import urllib.request
                urllib.request.urlretrieve(src, str(dest))
                log.info("  Downloaded video from src: %s", dest.name)
                return True
        except Exception:
            continue

    log.error("  Could not download video")
    page.screenshot(path=str(AUTOMATE_DIR / "debug_vid_dl_fail.png"))
    return False


# ── Public API ─────────────────────────────────────────────────────────────


def generate_images(
    project: ProjectData,
    dry_run: bool = False,
    headless: bool = False,
) -> list[Path]:
    """Generate images for all scenes in a project."""
    _ensure_deps()
    ppath = project_path(project.name)
    generated: list[Path] = []

    scenes_to_gen = []
    for scene in project.scenes:
        filename = scene.save_image_as or f"scene_{scene.number:02d}_{scene.name.lower()}.png"
        dest = ppath / filename
        if dest.exists():
            log.info("[%s] Scene %d image exists, skipping: %s", project.name, scene.number, filename)
            generated.append(dest)
        elif not scene.image_prompt:
            log.warning("[%s] Scene %d has no image prompt, skipping", project.name, scene.number)
        elif dry_run:
            log.info("[%s] DRY RUN — would generate image for scene %d: %s", project.name, scene.number, filename)
        else:
            scenes_to_gen.append((scene, filename, dest))

    if not scenes_to_gen:
        return generated

    pw, browser = _launch_browser(headless=headless)
    try:
        page = browser.pages[0] if browser.pages else browser.new_page()
        _apply_stealth(page)

        # Verify logged in
        _nav(page, IMAGE_GEN_URL)
        if not _is_logged_in(page):
            log.error("  Not logged in! Run login_once.py first.")
            raise RuntimeError("Not logged in to Higgsfield")

        for scene, filename, dest in scenes_to_gen:
            log.info("[%s] Generating image for scene %d: %s", project.name, scene.number, filename)

            for attempt in range(1, API_MAX_RETRIES + 1):
                try:
                    success = _generate_single_image(
                        page, scene.image_prompt, HIGGSFIELD_ASPECT_RATIO, dest
                    )
                    if success:
                        generated.append(dest)
                        break
                    raise RuntimeError("Generation or download failed")
                except Exception as e:
                    if attempt == API_MAX_RETRIES:
                        log.error("[%s] Scene %d failed after %d attempts: %s",
                                  project.name, scene.number, API_MAX_RETRIES, e)
                    else:
                        log.warning("[%s] Scene %d attempt %d failed: %s — retrying...",
                                    project.name, scene.number, attempt, e)
                        time.sleep(5)

            time.sleep(API_CALL_DELAY)

    finally:
        browser.close()
        pw.stop()

    return generated


def generate_videos(
    project: ProjectData,
    dry_run: bool = False,
    headless: bool = False,
) -> list[Path]:
    """Generate videos from images for all scenes."""
    _ensure_deps()
    ppath = project_path(project.name)
    cdir = clips_dir(project.name)
    cdir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []

    scenes_to_gen = []
    for scene in project.scenes:
        video_filename = scene.save_video_as or f"scene_{scene.number:02d}_{scene.name.lower()}.mp4"
        video_dest = cdir / video_filename
        image_filename = scene.save_image_as or f"scene_{scene.number:02d}_{scene.name.lower()}.png"
        image_path = ppath / image_filename

        if video_dest.exists():
            log.info("[%s] Scene %d video exists, skipping: %s", project.name, scene.number, video_filename)
            generated.append(video_dest)
        elif not image_path.exists():
            log.warning("[%s] Scene %d source image not found: %s — skipping video",
                        project.name, scene.number, image_filename)
        elif not scene.animation_prompt:
            log.warning("[%s] Scene %d has no animation prompt, skipping", project.name, scene.number)
        elif dry_run:
            log.info("[%s] DRY RUN — would generate video for scene %d: %s",
                     project.name, scene.number, video_filename)
        else:
            scenes_to_gen.append((scene, image_path, video_filename, video_dest))

    if not scenes_to_gen:
        return generated

    pw, browser = _launch_browser(headless=headless)
    try:
        page = browser.pages[0] if browser.pages else browser.new_page()
        _apply_stealth(page)

        _nav(page, VIDEO_GEN_URL)
        if not _is_logged_in(page):
            log.error("  Not logged in! Run login_once.py first.")
            raise RuntimeError("Not logged in to Higgsfield")

        for scene, image_path, video_filename, video_dest in scenes_to_gen:
            log.info("[%s] Generating video for scene %d: %s", project.name, scene.number, video_filename)

            for attempt in range(1, API_MAX_RETRIES + 1):
                try:
                    success = _generate_single_video(
                        page, image_path, scene.animation_prompt, HIGGSFIELD_ASPECT_RATIO, video_dest
                    )
                    if success:
                        generated.append(video_dest)
                        break
                    raise RuntimeError("Video generation or download failed")
                except Exception as e:
                    if attempt == API_MAX_RETRIES:
                        log.error("[%s] Scene %d video failed after %d attempts: %s",
                                  project.name, scene.number, API_MAX_RETRIES, e)
                    else:
                        log.warning("[%s] Scene %d video attempt %d failed: %s — retrying...",
                                    project.name, scene.number, attempt, e)
                        time.sleep(5)

            time.sleep(API_CALL_DELAY)

    finally:
        browser.close()
        pw.stop()

    return generated


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    from prompt_parser import parse_project, parse_all_projects

    dry = "--dry-run" in sys.argv
    headless = "--headless" in sys.argv

    if "--project" in sys.argv:
        idx = sys.argv.index("--project") + 1
        projects = [parse_project(sys.argv[idx])]
    else:
        projects = parse_all_projects()

    step = "all"
    if "--images-only" in sys.argv:
        step = "images"
    elif "--videos-only" in sys.argv:
        step = "videos"

    for p in projects:
        log.info("\n=== %s ===", p.name)
        if step in ("all", "images"):
            generate_images(p, dry_run=dry, headless=headless)
        if step in ("all", "videos"):
            generate_videos(p, dry_run=dry, headless=headless)
