"""Parse guide files into structured data for each nursery rhyme project."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from config import (
    ROOT_DIR,
    STEP_BY_STEP_GUIDE,
    SUNO_GUIDE,
    EDITING_GUIDE,
    discover_projects,
    project_path,
)


@dataclass
class Scene:
    number: int
    name: str
    image_prompt: str = ""
    animation_prompt: str = ""
    save_image_as: str = ""
    save_video_as: str = ""


@dataclass
class YouTubeMetadata:
    title: str = ""
    description: str = ""
    tags: list[str] = field(default_factory=list)
    category: str = "Education"
    made_for_kids: bool = True


@dataclass
class AudioFiles:
    main_song_filename: str = ""
    cta_filename: str = ""


@dataclass
class EdgeTTSCommand:
    voice: str = ""
    text: str = ""
    output_file: str = ""
    rate: str = ""
    full_command: str = ""


@dataclass
class ProjectData:
    name: str
    path: Path
    scenes: list[Scene] = field(default_factory=list)
    youtube: YouTubeMetadata = field(default_factory=YouTubeMetadata)
    audio: AudioFiles = field(default_factory=AudioFiles)
    edge_tts: EdgeTTSCommand = field(default_factory=EdgeTTSCommand)
    clips_dir_name: str = ""


# ── Step-by-step guide parser ──────────────────────────────────────────────


def _parse_quick_reference_images(text: str) -> list[Scene]:
    """Parse the QUICK REFERENCE: ALL IMAGE PROMPTS (or ALL PROMPTS) section."""
    scenes: list[Scene] = []

    # Try both header variants
    section_match = re.search(
        r"QUICK REFERENCE: ALL (?:IMAGE )?PROMPTS[^\n]*\n=+\n(.*?)(?:\n=+|\Z)",
        text,
        re.DOTALL,
    )
    if not section_match:
        return scenes

    section = section_match.group(1)

    # Format 1: SCENE N (NAME): prompt text
    for m in re.finditer(
        r"SCENE\s+(\d+)\s*\(([^)]+)\)\s*:\s*(.+?)(?=\nSCENE\s+\d|\Z)",
        section,
        re.DOTALL,
    ):
        num = int(m.group(1))
        name = m.group(2).strip()
        prompt = m.group(3).strip()
        scenes.append(Scene(number=num, name=name, image_prompt=prompt))

    # Format 2: SCENE N:\nprompt (no parenthetical name — baa_baa_black_sheep)
    if not scenes:
        # First, extract scene names from Part 1 headers
        name_map: dict[int, str] = {}
        for nm in re.finditer(
            r"^-+\nSCENE\s+(\d+)\s*:\s*([A-Z][A-Z_ /]+)",
            text,
            re.MULTILINE,
        ):
            name_map[int(nm.group(1))] = nm.group(2).strip().split(" - ")[0].strip().replace(" / ", "_").replace(" ", "_")

        for m in re.finditer(
            r"SCENE\s+(\d+)\s*:\s*\n(.+?)(?=\nSCENE\s+\d|\Z)",
            section,
            re.DOTALL,
        ):
            num = int(m.group(1))
            prompt = m.group(2).strip()
            name = name_map.get(num, f"SCENE_{num}")
            scenes.append(Scene(number=num, name=name, image_prompt=prompt))

    return scenes


def _parse_quick_reference_animations(text: str, scenes: list[Scene]) -> None:
    """Parse ANIMATION PROMPTS QUICK REFERENCE and attach to existing scenes."""
    section_match = re.search(
        r"ANIMATION PROMPTS QUICK REFERENCE[^\n]*\n=+\n(.*?)(?:\n=+|\Z)",
        text,
        re.DOTALL,
    )
    if not section_match:
        return

    section = section_match.group(1)
    scene_map = {s.number: s for s in scenes}
    for m in re.finditer(
        r"SCENE\s+(\d+)\s*:\s*(.+?)(?=\nSCENE\s+\d|\Z)",
        section,
        re.DOTALL,
    ):
        num = int(m.group(1))
        prompt = m.group(2).strip()
        if num in scene_map:
            scene_map[num].animation_prompt = prompt


def _parse_save_filenames(text: str, scenes: list[Scene], project_name: str) -> str:
    """Extract SAVE AS filenames from Part 1 and Part 2."""
    # Image filenames — handle both scene_01 and scene1 formats
    for m in re.finditer(r"(?:SAVE AS|save as|Download and save as):\s*(scene\d?_?\d+_?\w+\.png)", text, re.IGNORECASE):
        filename = m.group(1)
        num_match = re.search(r"scene_?(\d+)", filename)
        if num_match:
            num = int(num_match.group(1))
            for s in scenes:
                if s.number == num:
                    s.save_image_as = filename
                    break

    # Video filenames — handle clips dir prefix and both naming conventions
    for m in re.finditer(r"(?:SAVE|save|download).*?:\s*(?:\w+_?clips/)?(scene\d?_?\d+_?\w+\.mp4)", text, re.IGNORECASE):
        filename = m.group(1)
        num_match = re.search(r"scene_?(\d+)", filename)
        if num_match:
            num = int(num_match.group(1))
            for s in scenes:
                if s.number == num:
                    s.save_video_as = filename
                    break

    # Derive clips dir name from the full SAVE AS path
    clips_match = re.search(r"(?:SAVE|save|download).*?:\s*(\w+_?clips)/", text, re.IGNORECASE)
    if clips_match:
        return clips_match.group(1)
    return f"{project_name}_clips"


def _fallback_parse_prompts(text: str) -> list[Scene]:
    """Fallback: parse prompts from scene blocks. Handles multiple formats:
    - COPY THIS PROMPT: (baa_baa_black_sheep, most projects)
    - PROMPT: (hey_diddle_diddle)
    - IMAGE PROMPT: (three_blind_mice)
    """
    scenes: list[Scene] = []

    # Strategy 1: "COPY THIS PROMPT:" followed by prompt text
    if not scenes:
        for m in re.finditer(
            r"SCENE\s+(\d+)\s*:\s*(\w+).*?\nCOPY THIS PROMPT:\s*\n+(.+?)(?=\n(?:WHAT TO LOOK FOR|GENERATE|$))",
            text,
            re.DOTALL,
        ):
            num = int(m.group(1))
            name = m.group(2).strip()
            prompt = m.group(3).strip()
            scenes.append(Scene(number=num, name=name, image_prompt=prompt))

    # Strategy 2: "PROMPT:" label (hey_diddle_diddle format)
    if not scenes:
        for m in re.finditer(
            r"SCENE\s+(\d+)\s*:\s*(\w+).*?\n\s*PROMPT:\s*\n(.+?)(?=\nSAVE AS:|\nWHAT TO LOOK FOR:)",
            text,
            re.DOTALL,
        ):
            num = int(m.group(1))
            name = m.group(2).strip()
            prompt = m.group(3).strip()
            scenes.append(Scene(number=num, name=name, image_prompt=prompt))

    # Strategy 3: "IMAGE PROMPT:" label (three_blind_mice format)
    if not scenes:
        for m in re.finditer(
            r"SCENE\s+(\d+)\s*:\s*(\w+).*?\nIMAGE PROMPT:\s*\n-*\n(.+?)(?=\nGENERATION STEPS:|\nQUALITY CHECKLIST:)",
            text,
            re.DOTALL,
        ):
            num = int(m.group(1))
            name = m.group(2).strip()
            prompt = m.group(3).strip()
            scenes.append(Scene(number=num, name=name, image_prompt=prompt))

    # Parse animation prompts — multiple strategies
    # Strategy A: "COPY THIS PROMPT:" in ANIMATION section
    for m in re.finditer(
        r"SCENE\s+(\d+)\s+ANIMATION.*?\nCOPY THIS PROMPT:\s*\n(.+?)(?=\nSAVE AS:)",
        text,
        re.DOTALL,
    ):
        num = int(m.group(1))
        prompt = m.group(2).strip()
        for s in scenes:
            if s.number == num:
                s.animation_prompt = prompt
                break

    # Strategy B: Quoted animation prompts (hey_diddle_diddle format)
    # SCENE N - NAME:\n"prompt"
    for m in re.finditer(
        r'SCENE\s+(\d+)\s*-\s*\w+.*?:\s*\n"([^"]+)"',
        text,
    ):
        num = int(m.group(1))
        prompt = m.group(2).strip()
        for s in scenes:
            if s.number == num and not s.animation_prompt:
                s.animation_prompt = prompt
                break

    # Strategy C: "Animation Prompt:" inline (three_blind_mice format)
    for m in re.finditer(
        r'FOR SCENE\s+(\d+)\s*\(.*?\).*?Animation Prompt:\s*\n\s*"([^"]+)"',
        text,
        re.DOTALL,
    ):
        num = int(m.group(1))
        prompt = m.group(2).strip()
        for s in scenes:
            if s.number == num and not s.animation_prompt:
                s.animation_prompt = prompt
                break

    # Strategy D: "N. Animation Prompt:" inline (three_blind_mice alt)
    for m in re.finditer(
        r'(?:\d+\.\s*)?Animation Prompt:\s*\n\s*"([^"]+)".*?(?:download|save)\s+as:\s*scene_?(\d+)',
        text,
        re.DOTALL | re.IGNORECASE,
    ):
        prompt = m.group(1).strip()
        num = int(m.group(2))
        for s in scenes:
            if s.number == num and not s.animation_prompt:
                s.animation_prompt = prompt
                break

    return scenes


def parse_step_by_step(filepath: Path, project_name: str) -> tuple[list[Scene], str]:
    """Parse YOUR_STEP_BY_STEP_GUIDE.txt. Returns (scenes, clips_dir_name)."""
    text = filepath.read_text(encoding="utf-8")

    scenes = _parse_quick_reference_images(text)
    if not scenes:
        scenes = _fallback_parse_prompts(text)

    _parse_quick_reference_animations(text, scenes)
    clips_dir_name = _parse_save_filenames(text, scenes, project_name)
    if clips_dir_name is None:
        clips_dir_name = f"{project_name}_clips"

    return scenes, clips_dir_name


# ── Suno guide parser ─────────────────────────────────────────────────────


def parse_suno_guide(filepath: Path) -> tuple[EdgeTTSCommand, str]:
    """Parse SUNO_SONG_GUIDE.txt for edge-tts command and main song filename."""
    text = filepath.read_text(encoding="utf-8")

    tts = EdgeTTSCommand()

    # Extract full edge-tts command line
    tts_match = re.search(r"(edge-tts\s+--voice\s+.+)", text)
    if tts_match:
        cmd = tts_match.group(1).strip()
        tts.full_command = cmd

        voice_match = re.search(r'--voice\s+"?([^"\s]+)"?', cmd)
        if voice_match:
            tts.voice = voice_match.group(1)

        text_match = re.search(r'--text\s+"([^"]+)"', cmd)
        if text_match:
            tts.text = text_match.group(1)

        output_match = re.search(r'--write-media\s+"?([^"\s]+)"?', cmd)
        if output_match:
            tts.output_file = output_match.group(1)

        rate_match = re.search(r'--rate\s+"?([^"\s]+)"?', cmd)
        if rate_match:
            tts.rate = rate_match.group(1)

    # Extract main song save path — multiple patterns
    song_filename = ""
    # Pattern 1: "Save to: project/audio_v2/filename.mp3"
    song_match = re.search(r"Save to:\s*\S+/audio_v2/(\S+\.mp3)", text)
    if song_match:
        song_filename = song_match.group(1)

    # Pattern 2: "Download as: filename.mp3" (then "Save to: audio_v2/")
    if not song_filename:
        song_match = re.search(r"Download as:\s*(\w+\.mp3)", text)
        if song_match:
            song_filename = song_match.group(1)

    # Pattern 3: Look for the song filename in the checklist
    if not song_filename:
        song_match = re.search(r"☐\s+(\w+(?:_suno|_sung_version)\.mp3)", text)
        if song_match:
            song_filename = song_match.group(1)

    return tts, song_filename


# ── Editing guide parser ──────────────────────────────────────────────────


def parse_editing_guide(filepath: Path) -> tuple[YouTubeMetadata, AudioFiles]:
    """Parse FINAL_EDITING_GUIDE.txt for YouTube metadata and audio file info."""
    text = filepath.read_text(encoding="utf-8")

    yt = YouTubeMetadata()
    audio = AudioFiles()

    # YouTube title — multiple formats:
    # "TITLE: text", "TITLE (under 40 characters):\ntext",
    # "TITLE OPTIONS (Pick ONE...):\nOption 1: "text""
    title_match = re.search(r"^TITLE\s*(?:\([^)]*\))?\s*:\s*\n([^\n]+)$", text, re.MULTILINE)
    if not title_match:
        title_match = re.search(r"^TITLE:\s*(.+)$", text, re.MULTILINE)
    if title_match:
        yt.title = title_match.group(1).strip()

    # If title is "TITLE OPTIONS" style, pick first quoted option
    if not yt.title or yt.title.lower().startswith("option"):
        options_match = re.search(r'TITLE OPTIONS[^:]*:.*?Option 1:\s*"([^"]+)"', text, re.DOTALL)
        if options_match:
            yt.title = options_match.group(1).strip()

    # YouTube description — from DESCRIPTION: to next section header or TAGS:
    desc_match = re.search(
        r"^DESCRIPTION:\s*\n(.*?)(?=^TAGS:|^SETTINGS:|^=)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if desc_match:
        yt.description = desc_match.group(1).strip()

    # Tags
    tags_match = re.search(
        r"^TAGS:\s*\n(.*?)(?=^SETTINGS:|^=)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if tags_match:
        raw_tags = tags_match.group(1).strip()
        yt.tags = [t.strip() for t in raw_tags.split(",") if t.strip()]

    # Audio files — try header format first
    main_match = re.search(r"Main Song:\s*audio_v2/(\S+)", text)
    if main_match:
        audio.main_song_filename = main_match.group(1)

    cta_match = re.search(r"CTA Ending:\s*audio_v2/(\S+)", text)
    if cta_match:
        audio.cta_filename = cta_match.group(1)

    # Fallback: find audio filenames mentioned inline
    if not audio.main_song_filename:
        song_match = re.search(r"(\w+_sung_version\.mp3)", text)
        if not song_match:
            song_match = re.search(r"audio_v2/(\w+\.mp3)", text)
        if song_match:
            audio.main_song_filename = song_match.group(1)

    if not audio.cta_filename:
        cta_inline = re.search(r"(cta_\w+\.mp3)", text)
        if cta_inline:
            audio.cta_filename = cta_inline.group(1)

    return yt, audio


# ── Combined parser ────────────────────────────────────────────────────────


def parse_project(project_name: str) -> ProjectData:
    """Parse all guide files for a single project into a ProjectData object."""
    ppath = project_path(project_name)
    data = ProjectData(name=project_name, path=ppath)

    # Step-by-step guide
    guide_file = ppath / STEP_BY_STEP_GUIDE
    if guide_file.exists():
        data.scenes, data.clips_dir_name = parse_step_by_step(guide_file, project_name)

    # Suno guide
    suno_file = ppath / SUNO_GUIDE
    if suno_file.exists():
        data.edge_tts, song_filename = parse_suno_guide(suno_file)
        if song_filename:
            data.audio.main_song_filename = song_filename

    # Editing guide
    editing_file = ppath / EDITING_GUIDE
    if editing_file.exists():
        data.youtube, audio_info = parse_editing_guide(editing_file)
        # Editing guide audio info takes precedence if suno guide didn't have it
        if audio_info.main_song_filename and not data.audio.main_song_filename:
            data.audio.main_song_filename = audio_info.main_song_filename
        if audio_info.cta_filename:
            data.audio.cta_filename = audio_info.cta_filename

    # Fallback: derive CTA filename from edge-tts output if not set
    if not data.audio.cta_filename and data.edge_tts.output_file:
        # output_file is like "audio_v2/cta_ana.mp3"
        data.audio.cta_filename = Path(data.edge_tts.output_file).name

    return data


def parse_all_projects() -> list[ProjectData]:
    """Parse all discovered nursery rhyme projects."""
    return [parse_project(name) for name in discover_projects()]


# ── CLI: dry-run test ──────────────────────────────────────────────────────

if __name__ == "__main__":
    projects = parse_all_projects()
    for p in projects:
        print(f"\n{'='*60}")
        print(f"PROJECT: {p.name}")
        print(f"{'='*60}")
        print(f"  Path: {p.path}")
        print(f"  Clips dir: {p.clips_dir_name}")
        print(f"  Scenes: {len(p.scenes)}")
        for s in p.scenes:
            print(f"    Scene {s.number} ({s.name}):")
            print(f"      Image prompt: {s.image_prompt[:80]}...")
            print(f"      Animation:    {s.animation_prompt[:80]}..." if s.animation_prompt else "      Animation:    (none)")
            print(f"      Save image:   {s.save_image_as}")
            print(f"      Save video:   {s.save_video_as}")
        print(f"  YouTube title: {p.youtube.title}")
        print(f"  YouTube tags:  {len(p.youtube.tags)} tags")
        print(f"  Main song:     {p.audio.main_song_filename}")
        print(f"  CTA file:      {p.audio.cta_filename}")
        print(f"  Edge-TTS voice: {p.edge_tts.voice}")
        print(f"  Edge-TTS text:  {p.edge_tts.text}")
    print(f"\nTotal projects parsed: {len(projects)}")
