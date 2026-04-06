#!/usr/bin/env python3
"""
Image-to-Video using Google AI Studio (Veo) - FREE
"""

from google import genai
from google.genai import types
import time
import base64
from pathlib import Path

# === PASTE YOUR API KEY HERE ===
API_KEY = "AIzaSyBTNuM2qoaoojZdM0aEJx1k-rEatrZj00s"
# ===============================

INPUT_DIR = Path("baa_baa_clips/photos for video ")
OUTPUT_DIR = Path("baa_baa_clips/videos")
OUTPUT_DIR.mkdir(exist_ok=True)

SCENES = [
    ("blablaphoto1.png", "scene_01_hook.mp4",
     "Wool puppet sheep blinks slowly, subtle head tilt toward camera, stop-motion style movement"),
    ("blablaphoto2.png", "scene_02_question.mp4",
     "Felt farmer puppet steps toward wool sheep puppet, sheep turns head, stop-motion jerky movement"),
    ("blablaphoto3.png", "scene_03_answer.mp4",
     "Wool sheep puppet nods head proudly, bags shift slightly, stop-motion animation"),
    ("blablaphoto4.png", "scene_04_master.mp4",
     "Felt gentleman puppet receives wool bag with grateful nod, stop-motion movement"),
    ("blablaphoto5.png", "scene_05_dame.mp4",
     "Felt woman puppet accepts wool bag with gentle smile, flowers sway, stop-motion"),
    ("blablaphoto6.png", "scene_06_littleboy.mp4",
     "Black sheep puppet places wool bag at doorstep, looks around warmly, stop-motion"),
    ("blablaphoto7.png", "scene_07_cta.mp4",
     "All felt puppets look toward camera together, subtle happy movements, stop-motion"),
]


def main():
    print("=" * 60)
    print("BAA BAA BLACK SHEEP - Google Veo Video Generation")
    print("=" * 60)

    client = genai.Client(api_key=API_KEY)

    for input_file, output_file, prompt in SCENES:
        image_path = INPUT_DIR / input_file
        output_path = OUTPUT_DIR / output_file

        if not image_path.exists():
            print(f"\n[SKIP] {input_file} not found")
            continue

        if output_path.exists():
            print(f"\n[SKIP] {output_file} already exists")
            continue

        print(f"\n[{input_file}]")
        print(f"  Prompt: {prompt[:50]}...")

        try:
            # Read image
            with open(image_path, "rb") as f:
                image_data = f.read()

            # Upload image to Google
            print("  Uploading image...")
            uploaded_file = client.files.upload(
                file=image_path,
                config={"mime_type": "image/png"}
            )

            # Generate video
            print("  Generating video (this takes 1-3 minutes)...")
            operation = client.models.generate_videos(
                model="veo-2.0-generate-001",
                prompt=prompt,
                image=uploaded_file,
                config=types.GenerateVideosConfig(
                    aspect_ratio="9:16",
                    number_of_videos=1,
                )
            )

            # Wait for completion
            while not operation.done:
                print(f"    Waiting... ({operation.metadata})")
                time.sleep(30)
                operation = client.operations.get(operation)

            # Download result
            print("  Downloading video...")
            video = operation.result.generated_videos[0]
            client.files.download(file=video.video, path=output_path)

            print(f"  [DONE] Saved: {output_path}")

        except Exception as e:
            print(f"  [ERROR] {e}")

    print("\n" + "=" * 60)
    print("Complete! Videos saved to: baa_baa_clips/videos/")
    print("=" * 60)


if __name__ == "__main__":
    main()
