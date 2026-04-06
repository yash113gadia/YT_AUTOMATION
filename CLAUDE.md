# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a YouTube Shorts production workspace for creating AI-generated kids mini-story content. The workflow uses Higgsfield AI for visuals, Edge-TTS/Suno for audio, and CapCut for final assembly.

**Target format:** 30–58 second vertical videos (9:16, 1080x1920) for ages 3–10.

## Production Pipeline

### 7-Phase Workflow
1. **Ideation** — Story themes, one-line loglines, series planning
2. **Scripting** — 80–120 word narration scripts with visual directions per scene
3. **Voiceover** — Edge-TTS (free) or ElevenLabs for kid-friendly narration
4. **Visual Generation** — Higgsfield AI for images (Nano Banana Pro/Seedream 4.5) then Image-to-Video animation
5. **Video Assembly** — CapCut or DaVinci Resolve editing
6. **Music & SFX** — Pixabay, Freesound, YouTube Audio Library
7. **Upload** — YouTube optimization with "Made for Kids" compliance (COPPA)

### Story Structure (5-Beat Format)
| Beat | Duration | Purpose |
|------|----------|---------|
| HOOK | 0–3 sec | Grab attention |
| SETUP | 3–12 sec | Introduce character |
| CONFLICT | 12–28 sec | The challenge |
| RESOLUTION | 28–42 sec | Heartwarming payoff |
| CTA | 42–50 sec | Engagement prompt |

## Active Project: baa_baa_black_sheep

A "Baa Baa Black Sheep" nursery rhyme Short using wool/felt stop-motion animation style.

### File Structure
```
baa_baa_black_sheep/
├── audio/                          # Edge-TTS narration clips (per scene)
├── audio_v2/                       # Suno song + CTA voice
│   ├── baa_baa_missmon.mp3        # Main sung version (23 sec)
│   └── cta_maisie.mp3             # CTA ending (4 sec)
├── baa_baa_clips/                  # Generated video clips (output)
├── YOUR_STEP_BY_STEP_GUIDE.txt    # Higgsfield prompts + instructions
├── SUNO_SONG_GUIDE.txt            # Suno AI song generation guide
├── FINAL_EDITING_GUIDE.txt        # CapCut assembly + YouTube upload
└── higgsfield_prompts*.txt        # Image/video prompts
```

### Scene Timing (27 sec total)
| Scene | Time | Content |
|-------|------|---------|
| 1. Hook | 0:00–0:04 | Sheep close-up |
| 2. Question | 0:04–0:07 | Farmer approaches |
| 3. Answer | 0:07–0:12 | Three wool bags |
| 4. Master | 0:12–0:15 | Gentleman receives |
| 5. Dame | 0:15–0:18 | Woman at cottage |
| 6. Little Boy | 0:18–0:23 | Boy hugs wool |
| 7. CTA | 0:23–0:27 | Group scene + question |

## Key Tools & Resources

| Tool | Purpose |
|------|---------|
| **Higgsfield AI** | Image generation (9:16 portrait) + Image-to-Video animation |
| **Edge-TTS** | Free voiceover (`pip install edge-tts`). Best voices: `en-US-AnaNeural`, `en-GB-SoniaNeural` |
| **Suno AI** | Sung nursery rhyme generation (suno.com) |
| **CapCut** | Video assembly, auto-captions, color grading |

## Higgsfield Prompt Formula

```
[Subject doing action], [setting/environment], [lighting description], [camera angle],
photorealistic, 4K, cinematic, soft lighting, child-friendly, warm tones
```

For stop-motion style add: `wool puppet, felt texture, stop-motion animation style, Aardman style, handcrafted`

## Export Settings

- Resolution: 1080x1920 (9:16)
- Frame rate: 30fps
- Format: MP4 (H.264)
- Captions: 40–60pt bold white with black outline, centered in safe zone

## YouTube Settings

- **Audience**: Always mark "Made for Kids" (COPPA required)
- **Title**: Under 40 characters, emotionally engaging
- **Hashtags**: `#Shorts #KidsStory #NurseryRhymes #BedtimeStory`
