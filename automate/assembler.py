"""Assemble video clips + audio into final YouTube Short using ffmpeg.

Based on the proven approach from baa_baa_black_sheep/assemble_video_v3.sh.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

from config import (
    RESOLUTION,
    FPS,
    VIDEO_CODEC,
    AUDIO_CODEC,
    AUDIO_BITRATE,
    CRF,
    audio_dir,
    clips_dir,
    output_dir,
)
from prompt_parser import ProjectData

log = logging.getLogger(__name__)

WIDTH, HEIGHT = RESOLUTION


def _run(cmd: list[str], label: str) -> str:
    """Run a subprocess, raise on failure, return stdout."""
    log.debug("  CMD: %s", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{label} failed:\n{result.stderr}")
    return result.stdout.strip()


def _ffprobe_duration(filepath: Path) -> float:
    """Get media duration in seconds via ffprobe."""
    out = _run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(filepath),
    ], f"ffprobe {filepath.name}")
    return float(out)


def _check_ffmpeg() -> bool:
    """Check that ffmpeg and ffprobe are available."""
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            log.error("%s not found. Install with: brew install ffmpeg", tool)
            return False
    return True


def assemble(project: ProjectData, dry_run: bool = False) -> Path | None:
    """Assemble a final video for the project. Returns output path or None."""
    if not _check_ffmpeg():
        return None

    adir = audio_dir(project.name)
    cdir = clips_dir(project.name)
    odir = output_dir(project.name)

    # ── Check prerequisites ────────────────────────────────────────────
    # Main song
    main_song = adir / project.audio.main_song_filename if project.audio.main_song_filename else None
    if not main_song or not main_song.exists():
        log.warning("[%s] Main song not found: %s — skipping assembly",
                    project.name, project.audio.main_song_filename or "(unknown)")
        log.warning("  Generate the song on suno.com and save to audio_v2/")
        return None

    # CTA audio
    cta_file = adir / project.audio.cta_filename if project.audio.cta_filename else None
    if not cta_file or not cta_file.exists():
        log.warning("[%s] CTA audio not found: %s — skipping assembly",
                    project.name, project.audio.cta_filename or "(unknown)")
        return None

    # Video clips — find all scene clips in order
    clip_files: list[Path] = []
    for scene in sorted(project.scenes, key=lambda s: s.number):
        filename = scene.save_video_as or f"scene_{scene.number:02d}_{scene.name.lower()}.mp4"
        clip_path = cdir / filename
        if not clip_path.exists():
            log.warning("[%s] Video clip missing: %s — skipping assembly", project.name, filename)
            return None
        clip_files.append(clip_path)

    if len(clip_files) < len(project.scenes):
        log.warning("[%s] Only %d/%d clips found — skipping assembly",
                    project.name, len(clip_files), len(project.scenes))
        return None

    final_output = odir / f"{project.name}_FINAL.mp4"

    if final_output.exists():
        log.info("[%s] Final video already exists: %s", project.name, final_output.name)
        return final_output

    if dry_run:
        log.info("[%s] DRY RUN — would assemble %d clips + audio -> %s",
                 project.name, len(clip_files), final_output.name)
        return None

    log.info("[%s] Assembling final video...", project.name)
    odir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="yt_assembly_") as tmp:
        tmp_dir = Path(tmp)

        # Step 1: Combine audio (main song + CTA)
        log.info("  Step 1: Combining audio...")
        combined_audio = tmp_dir / "combined_audio.mp3"
        _run([
            "ffmpeg", "-y",
            "-i", str(main_song),
            "-i", str(cta_file),
            "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1[out]",
            "-map", "[out]",
            str(combined_audio),
            "-loglevel", "error",
        ], "Combine audio")

        total_audio = _ffprobe_duration(combined_audio)
        log.info("  Audio duration: %.2fs", total_audio)

        # Step 2: Calculate per-clip duration and trim clips
        num_clips = len(clip_files)
        clip_dur = total_audio / num_clips
        log.info("  Step 2: Trimming %d clips to %.2fs each...", num_clips, clip_dur)

        trimmed_clips: list[Path] = []
        for i, clip in enumerate(clip_files):
            trimmed = tmp_dir / f"clip_{i+1:02d}.mp4"
            _run([
                "ffmpeg", "-y",
                "-i", str(clip),
                "-t", f"{clip_dur:.4f}",
                "-vf", f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
                       f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,fps={FPS}",
                "-c:v", VIDEO_CODEC, "-preset", "fast", "-crf", str(CRF),
                "-an",
                str(trimmed),
                "-loglevel", "error",
            ], f"Trim clip {i+1}")
            trimmed_clips.append(trimmed)

        # Step 3: Concatenate clips
        log.info("  Step 3: Concatenating clips...")
        concat_list = tmp_dir / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{c.name}'" for c in trimmed_clips)
        )
        video_only = tmp_dir / "video_only.mp4"
        _run([
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0",
            "-i", str(concat_list),
            "-c", "copy",
            str(video_only),
            "-loglevel", "error",
        ], "Concatenate clips")

        video_dur = _ffprobe_duration(video_only)
        log.info("  Video duration: %.2fs", video_dur)

        # Step 4: Merge audio + video
        log.info("  Step 4: Adding audio...")
        _run([
            "ffmpeg", "-y",
            "-i", str(video_only),
            "-i", str(combined_audio),
            "-c:v", "copy",
            "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
            "-shortest",
            str(final_output),
            "-loglevel", "error",
        ], "Merge audio+video")

    final_dur = _ffprobe_duration(final_output)
    log.info("  COMPLETE: %s (%.2fs)", final_output.name, final_dur)
    return final_output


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
        assemble(p, dry_run=dry)
