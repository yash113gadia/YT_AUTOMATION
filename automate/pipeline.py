#!/usr/bin/env python3
"""CLI orchestrator for the YT_AUTOMATION pipeline.

Usage:
  python pipeline.py --all                      # Run all projects, all steps
  python pipeline.py --project humpty_dumpty     # Run single project
  python pipeline.py --step images              # Run only image generation
  python pipeline.py --step videos              # Run only video generation
  python pipeline.py --step tts                 # Run only TTS generation
  python pipeline.py --step assembly            # Run only video assembly
  python pipeline.py --step upload              # Run only YouTube upload
  python pipeline.py --status                   # Show progress dashboard
  python pipeline.py --dry-run --all            # Preview without API calls

Steps run in order: images -> videos -> tts -> assembly -> upload
Suno songs are manual — the pipeline warns if they're missing.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

# Add automate dir to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import (
    PROGRESS_FILE,
    discover_projects,
    project_path,
    clips_dir,
    audio_dir,
    output_dir,
)
from prompt_parser import parse_project, parse_all_projects, ProjectData
from higgsfield_gen import generate_images, generate_videos
from tts_gen import generate_cta
from assembler import assemble
from youtube_upload import upload

log = logging.getLogger("pipeline")

STEPS = ["images", "videos", "tts", "assembly", "upload"]


# ── Progress tracking ─────────────────────────────────────────────────────


def _load_progress() -> dict:
    if PROGRESS_FILE.exists():
        return json.loads(PROGRESS_FILE.read_text())
    return {}


def _save_progress(progress: dict) -> None:
    PROGRESS_FILE.write_text(json.dumps(progress, indent=2))


def _update_progress(project_name: str, step: str, status: str) -> None:
    progress = _load_progress()
    if project_name not in progress:
        progress[project_name] = {}
    progress[project_name][step] = status
    _save_progress(progress)


# ── Status dashboard ──────────────────────────────────────────────────────


def _check_project_status(project_name: str) -> dict[str, str]:
    """Check actual file status for a project (not just progress.json)."""
    ppath = project_path(project_name)
    cdir = clips_dir(project_name)
    adir = audio_dir(project_name)
    odir = output_dir(project_name)

    status = {}

    # Images
    images = list(ppath.glob("scene_*.png"))
    status["images"] = f"{len(images)}/7" if images else "none"

    # Videos
    videos = list(cdir.glob("scene_*.mp4")) if cdir.exists() else []
    status["videos"] = f"{len(videos)}/7" if videos else "none"

    # Song (manual — Suno)
    song_files = list(adir.glob("*sung*")) + list(adir.glob("*song*")) if adir.exists() else []
    # Also check for any mp3 that's not the CTA
    if not song_files and adir.exists():
        all_mp3 = list(adir.glob("*.mp3"))
        song_files = [f for f in all_mp3 if "cta" not in f.name.lower()]
    status["song"] = "ready" if song_files else "MISSING (manual)"

    # CTA
    cta_files = list(adir.glob("cta_*")) if adir.exists() else []
    status["tts"] = "ready" if cta_files else "none"

    # Final video
    final = list(odir.glob("*FINAL*")) if odir.exists() else []
    status["assembly"] = "ready" if final else "none"

    return status


def show_status() -> None:
    """Print a progress dashboard for all projects."""
    projects = discover_projects()
    progress = _load_progress()

    print("\n" + "=" * 78)
    print("YT_AUTOMATION PIPELINE STATUS")
    print("=" * 78)
    print(f"\n{'Project':<30} {'Images':>8} {'Videos':>8} {'Song':>16} {'TTS':>6} {'Final':>8}")
    print("-" * 78)

    for name in projects:
        status = _check_project_status(name)
        print(f"{name:<30} {status['images']:>8} {status['videos']:>8} "
              f"{status['song']:>16} {status['tts']:>6} {status['assembly']:>8}")

    print("-" * 78)
    print(f"Total projects: {len(projects)}")

    # Check prerequisites
    print("\nPrerequisites:")

    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
        print("  playwright:         installed")
    except ImportError:
        print("  playwright:         NOT INSTALLED (pip install playwright && playwright install chromium)")

    import shutil
    print(f"  ffmpeg:             {'found' if shutil.which('ffmpeg') else 'NOT FOUND'}")

    try:
        import edge_tts  # noqa: F401
        print("  edge-tts:           installed")
    except ImportError:
        print("  edge-tts:           NOT INSTALLED (pip install edge-tts)")

    print()


# ── Run steps ─────────────────────────────────────────────────────────────


def run_step(project: ProjectData, step: str, dry_run: bool = False, headless: bool = False) -> bool:
    """Run a single pipeline step for a project. Returns True on success."""
    try:
        if step == "images":
            generate_images(project, dry_run=dry_run, headless=headless)

        elif step == "videos":
            generate_videos(project, dry_run=dry_run, headless=headless)

        elif step == "tts":
            generate_cta(project, dry_run=dry_run)

        elif step == "assembly":
            result = assemble(project, dry_run=dry_run)
            if result is None and not dry_run:
                return False

        elif step == "upload":
            result = upload(project, dry_run=dry_run)
            if result is None and not dry_run:
                return False

        if not dry_run:
            _update_progress(project.name, step, "done")
        return True

    except Exception as e:
        log.error("[%s] Step '%s' failed: %s", project.name, step, e)
        _update_progress(project.name, step, f"error: {e}")
        return False


def run_pipeline(
    project_names: list[str] | None = None,
    steps: list[str] | None = None,
    dry_run: bool = False,
    headless: bool = False,
) -> None:
    """Run the pipeline for given projects and steps."""
    if project_names:
        projects = [parse_project(name) for name in project_names]
    else:
        projects = parse_all_projects()

    if steps is None:
        steps = STEPS

    total = len(projects) * len(steps)
    done = 0

    for project in projects:
        log.info("\n%s", "=" * 60)
        log.info("PROJECT: %s", project.name)
        log.info("=" * 60)

        for step in steps:
            done += 1
            log.info("\n[%d/%d] %s — %s", done, total, project.name, step)
            success = run_step(project, step, dry_run=dry_run, headless=headless)
            if not success and step in ("images", "videos"):
                # If image/video gen fails, downstream steps can't proceed
                log.warning("  Skipping remaining steps for %s", project.name)
                done += len(steps) - steps.index(step) - 1
                break

    log.info("\n%s", "=" * 60)
    log.info("Pipeline complete. Run with --status to see results.")


# ── CLI ────────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(
        description="YT_AUTOMATION pipeline — automate nursery rhyme video production",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Steps (in order):
  images    — Generate images via Higgsfield AI
  videos    — Generate videos from images via Higgsfield AI
  tts       — Generate CTA voiceovers via Edge-TTS
  assembly  — Assemble final video with ffmpeg
  upload    — Upload to YouTube via Data API v3

Note: Suno song generation is manual. The pipeline checks for songs
and skips assembly/upload if they're not ready.

Examples:
  python pipeline.py --status
  python pipeline.py --all --dry-run
  python pipeline.py --project humpty_dumpty --step images
  python pipeline.py --step tts
  python pipeline.py --all
        """,
    )
    parser.add_argument("--all", action="store_true", help="Run all projects")
    parser.add_argument("--project", type=str, help="Run a single project by name")
    parser.add_argument("--step", type=str, choices=STEPS, help="Run only a specific step")
    parser.add_argument("--status", action="store_true", help="Show progress dashboard")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without API calls")
    parser.add_argument("--headless", action="store_true", help="Run browser in headless mode (no visible window)")

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
    )

    if args.status:
        show_status()
        return

    if not args.all and not args.project:
        parser.print_help()
        print("\nUse --all to run all projects, or --project <name> for one project.")
        print("Use --status to see current progress.")
        return

    project_names = None
    if args.project:
        available = discover_projects()
        if args.project not in available:
            print(f"Project '{args.project}' not found. Available projects:")
            for p in available:
                print(f"  {p}")
            sys.exit(1)
        project_names = [args.project]

    steps = [args.step] if args.step else None

    run_pipeline(project_names=project_names, steps=steps, dry_run=args.dry_run, headless=args.headless)


if __name__ == "__main__":
    main()
