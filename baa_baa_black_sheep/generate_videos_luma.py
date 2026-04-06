#!/usr/bin/env python3
"""
Opens Luma AI Dream Machine in browser for each image
Semi-automated approach - you upload, it generates
"""

import webbrowser
import time
from pathlib import Path

INPUT_DIR = Path("baa_baa_clips/photos for video ")

SCENES = [
    ("blablaphoto1.png", "Sheep puppet blinks slowly, subtle head tilt, wool texture shifts, stop-motion"),
    ("blablaphoto2.png", "Farmer steps toward sheep, sheep turns head, grass sways, stop-motion"),
    ("blablaphoto3.png", "Sheep nods proudly, wool bags shift slightly, stop-motion movement"),
    ("blablaphoto4.png", "Gentleman receives bag with grateful nod, sheep watches, stop-motion"),
    ("blablaphoto5.png", "Woman accepts bag with gentle smile, flowers sway, cozy stop-motion"),
    ("blablaphoto6.png", "Sheep places bag at doorstep, looks around warmly, stop-motion"),
    ("blablaphoto7.png", "All puppets look at camera, subtle happy movements, stop-motion"),
]

print("=" * 60)
print("LUMA AI DREAM MACHINE - Free Image to Video")
print("=" * 60)
print("\nSteps:")
print("1. Go to: https://lumalabs.ai/dream-machine")
print("2. Sign up free (Google account works)")
print("3. For each image:")
print("   - Click 'Image to Video'")
print("   - Upload the image")
print("   - Paste the motion prompt")
print("   - Generate and download")
print("\n" + "=" * 60)

print("\nYour images are in:")
print(f"  {INPUT_DIR.absolute()}")

print("\n" + "-" * 60)
print("PROMPTS TO COPY FOR EACH SCENE:")
print("-" * 60)

for filename, prompt in SCENES:
    path = INPUT_DIR / filename
    exists = "✓" if path.exists() else "✗"
    print(f"\n[{exists}] {filename}")
    print(f"    Prompt: {prompt}")

print("\n" + "=" * 60)
print("Opening Luma AI in your browser...")
webbrowser.open("https://lumalabs.ai/dream-machine")
