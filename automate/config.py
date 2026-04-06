"""Central configuration for YT_AUTOMATION pipeline."""

import os
from pathlib import Path

# ── Root paths ──────────────────────────────────────────────────────────────
ROOT_DIR = Path(__file__).resolve().parent.parent
AUTOMATE_DIR = Path(__file__).resolve().parent
PROGRESS_FILE = AUTOMATE_DIR / "progress.json"

# ── API keys (set via environment variables) ────────────────────────────────
YOUTUBE_CLIENT_SECRET_FILE = os.environ.get(
    "YOUTUBE_CLIENT_SECRET_FILE",
    str(AUTOMATE_DIR / "client_secret.json"),
)

# ── Higgsfield settings (browser automation via Playwright) ───────────────
HIGGSFIELD_ASPECT_RATIO = "9:16"
API_CALL_DELAY = 5          # seconds between browser actions
API_MAX_RETRIES = 3

# ── Video export settings ──────────────────────────────────────────────────
RESOLUTION = (1080, 1920)
FPS = 30
VIDEO_CODEC = "libx264"
AUDIO_CODEC = "aac"
AUDIO_BITRATE = "192k"
CRF = 18

# ── Excluded directories (not nursery rhyme projects) ──────────────────────
EXCLUDED_DIRS = {"automate", "venv", "__pycache__", ".git", "untitled folder"}

# ── Guide file names (consistent across all projects) ──────────────────────
STEP_BY_STEP_GUIDE = "YOUR_STEP_BY_STEP_GUIDE.txt"
SUNO_GUIDE = "SUNO_SONG_GUIDE.txt"
EDITING_GUIDE = "FINAL_EDITING_GUIDE.txt"


def discover_projects() -> list[str]:
    """Return sorted list of project directory names (nursery rhyme folders)."""
    projects = []
    for entry in sorted(ROOT_DIR.iterdir()):
        if entry.is_dir() and entry.name not in EXCLUDED_DIRS:
            # Must contain at least the step-by-step guide
            if (entry / STEP_BY_STEP_GUIDE).exists():
                projects.append(entry.name)
    return projects


def project_path(project_name: str) -> Path:
    """Return absolute path to a project directory."""
    return ROOT_DIR / project_name


def clips_dir(project_name: str) -> Path:
    """Return path to the video clips output directory."""
    return project_path(project_name) / f"{project_name}_clips"


def audio_dir(project_name: str) -> Path:
    """Return path to the audio_v2 directory."""
    return project_path(project_name) / "audio_v2"


def output_dir(project_name: str) -> Path:
    """Return path to the output directory."""
    return project_path(project_name) / "output"
