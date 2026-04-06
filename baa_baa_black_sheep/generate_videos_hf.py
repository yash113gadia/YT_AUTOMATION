#!/usr/bin/env python3
"""
Image-to-Video generator using Hugging Face Inference API (free)
Uses Stable Video Diffusion
"""

import requests
import base64
import time
from pathlib import Path

# Hugging Face API (free, no token required for public models)
API_URL = "https://api-inference.huggingface.co/models/stabilityai/stable-video-diffusion-img2vid-xt"

# Paths
INPUT_DIR = Path("baa_baa_clips/photos for video ")
OUTPUT_DIR = Path("baa_baa_clips/videos")
OUTPUT_DIR.mkdir(exist_ok=True)

SCENES = [
    ("blablaphoto1.png", "scene_01_hook.mp4"),
    ("blablaphoto2.png", "scene_02_question.mp4"),
    ("blablaphoto3.png", "scene_03_answer.mp4"),
    ("blablaphoto4.png", "scene_04_master.mp4"),
    ("blablaphoto5.png", "scene_05_dame.mp4"),
    ("blablaphoto6.png", "scene_06_littleboy.mp4"),
    ("blablaphoto7.png", "scene_07_cta.mp4"),
]


def generate_video(image_path: Path) -> bytes:
    """Send image to HF API and get video back"""
    with open(image_path, "rb") as f:
        image_data = f.read()

    # Try multiple times (model may be loading)
    for attempt in range(5):
        print(f"    Attempt {attempt + 1}/5...")
        response = requests.post(
            API_URL,
            headers={"Content-Type": "application/octet-stream"},
            data=image_data,
            timeout=300
        )

        if response.status_code == 200:
            return response.content
        elif response.status_code == 503:
            # Model is loading
            wait_time = response.json().get("estimated_time", 60)
            print(f"    Model loading, waiting {wait_time}s...")
            time.sleep(min(wait_time, 120))
        elif response.status_code == 429:
            print(f"    Rate limited, waiting 60s...")
            time.sleep(60)
        else:
            print(f"    Error {response.status_code}: {response.text[:200]}")
            time.sleep(30)

    raise Exception("Failed after 5 attempts")


def main():
    print("=" * 60)
    print("BAA BAA BLACK SHEEP - Video Generation (Hugging Face)")
    print("=" * 60)
    print("Note: This uses free HF API - may be slow/rate-limited")
    print("=" * 60)

    for input_file, output_file in SCENES:
        image_path = INPUT_DIR / input_file
        output_path = OUTPUT_DIR / output_file

        if not image_path.exists():
            print(f"\n[SKIP] {input_file} not found")
            continue

        if output_path.exists():
            print(f"\n[SKIP] {output_file} already exists")
            continue

        print(f"\n[{input_file}]")
        try:
            print("  Generating video (this may take a few minutes)...")
            video_data = generate_video(image_path)

            with open(output_path, "wb") as f:
                f.write(video_data)
            print(f"  [DONE] Saved: {output_path}")

        except Exception as e:
            print(f"  [ERROR] {e}")

    print("\n" + "=" * 60)
    print("Complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
