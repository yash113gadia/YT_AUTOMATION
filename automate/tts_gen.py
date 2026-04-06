"""Generate CTA voiceovers using edge-tts."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from config import audio_dir
from prompt_parser import ProjectData

log = logging.getLogger(__name__)


async def _generate_tts(voice: str, text: str, output: Path, rate: str = "") -> None:
    """Generate a single TTS audio file using edge-tts."""
    import edge_tts

    communicate = edge_tts.Communicate(text, voice, rate=rate or "+0%")
    output.parent.mkdir(parents=True, exist_ok=True)
    await communicate.save(str(output))


def generate_cta(project: ProjectData, dry_run: bool = False) -> Path | None:
    """Generate the CTA voiceover for a project. Returns output path or None."""
    tts = project.edge_tts
    if not tts.voice or not tts.text:
        log.warning("[%s] No edge-tts command found in SUNO_SONG_GUIDE.txt, skipping TTS", project.name)
        return None

    # Determine output path
    adir = audio_dir(project.name)
    if tts.output_file:
        # output_file is like "audio_v2/cta_ana.mp3"
        filename = Path(tts.output_file).name
    elif project.audio.cta_filename:
        filename = project.audio.cta_filename
    else:
        filename = "cta_ana.mp3"

    dest = adir / filename

    if dest.exists():
        log.info("[%s] CTA audio exists, skipping: %s", project.name, dest.name)
        return dest

    if dry_run:
        log.info("[%s] DRY RUN — would generate CTA: voice=%s text='%s' -> %s",
                 project.name, tts.voice, tts.text, dest)
        return None

    log.info("[%s] Generating CTA voiceover: %s", project.name, dest.name)
    log.info("  Voice: %s", tts.voice)
    log.info("  Text:  %s", tts.text)
    log.info("  Rate:  %s", tts.rate or "+0%")

    asyncio.run(_generate_tts(tts.voice, tts.text, dest, tts.rate))

    log.info("  Saved: %s", dest)
    return dest


# ── CLI ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    from prompt_parser import parse_project, parse_all_projects

    dry = "--dry-run" in sys.argv
    if "--project" in sys.argv:
        idx = sys.argv.index("--project") + 1
        projects = [parse_project(sys.argv[idx])]
    else:
        projects = parse_all_projects()

    for p in projects:
        generate_cta(p, dry_run=dry)

    print("\nDone.")
