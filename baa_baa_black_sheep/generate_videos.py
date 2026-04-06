#!/usr/bin/env python3
"""
Image-to-Video generator using Replicate API (direct HTTP calls)
Converts 7 scene images into animated video clips
"""

import requests
import base64
import time
import os
from pathlib import Path

API_TOKEN = "your_replicate_token_here"
HEADERS = {
    "Authorization": f"Token {API_TOKEN}",
    "Content-Type": "application/json",
}

# Paths
INPUT_DIR = Path("baa_baa_clips/photos for video ")
OUTPUT_DIR = Path("baa_baa_clips/videos")
OUTPUT_DIR.mkdir(exist_ok=True)

# Scene configurations
SCENES = [
    ("blablaphoto1.png", "scene_01_hook.mp4"),
    ("blablaphoto2.png", "scene_02_question.mp4"),
    ("blablaphoto3.png", "scene_03_answer.mp4"),
    ("blablaphoto4.png", "scene_04_master.mp4"),
    ("blablaphoto5.png", "scene_05_dame.mp4"),
    ("blablaphoto6.png", "scene_06_littleboy.mp4"),
    ("blablaphoto7.png", "scene_07_cta.mp4"),
]


def image_to_data_uri(image_path: Path) -> str:
    """Convert image to base64 data URI"""
    with open(image_path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    suffix = image_path.suffix.lower()
    mime = "image/png" if suffix == ".png" else "image/jpeg"
    return f"data:{mime};base64,{data}"


def create_prediction(image_uri: str) -> str:
    """Start a video generation prediction, return prediction ID"""
    response = requests.post(
        "https://api.replicate.com/v1/predictions",
        headers=HEADERS,
        json={
            "version": "3f0457e4619daac51203dedb472816fd4af51f3149fa7a9e0b5ffcf1b8172438",
            "input": {
                "input_image": image_uri,
                "motion_bucket_id": 40,
                "fps": 12,
                "cond_aug": 0.02,
            }
        }
    )
    response.raise_for_status()
    return response.json()["id"]


def wait_for_prediction(prediction_id: str) -> str:
    """Poll until prediction completes, return output URL"""
    url = f"https://api.replicate.com/v1/predictions/{prediction_id}"

    while True:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        data = response.json()
        status = data["status"]

        if status == "succeeded":
            return data["output"]
        elif status == "failed":
            raise Exception(f"Prediction failed: {data.get('error', 'Unknown error')}")
        elif status == "canceled":
            raise Exception("Prediction was canceled")

        print(f"    Status: {status}... waiting 10s")
        time.sleep(10)


def download_video(url: str, output_path: Path):
    """Download video from URL"""
    response = requests.get(url)
    response.raise_for_status()
    with open(output_path, "wb") as f:
        f.write(response.content)


def main():
    print("=" * 60)
    print("BAA BAA BLACK SHEEP - Video Generation")
    print("=" * 60)
    print(f"Input folder: {INPUT_DIR}")
    print(f"Output folder: {OUTPUT_DIR}")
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
            print("  Converting image to base64...")
            image_uri = image_to_data_uri(image_path)

            print("  Starting prediction...")
            prediction_id = create_prediction(image_uri)
            print(f"  Prediction ID: {prediction_id}")

            print("  Waiting for completion...")
            video_url = wait_for_prediction(prediction_id)

            print(f"  Downloading video...")
            download_video(video_url, output_path)
            print(f"  [DONE] Saved: {output_path}")

        except Exception as e:
            print(f"  [ERROR] {e}")

    print("\n" + "=" * 60)
    print("Complete! Videos saved to: baa_baa_clips/videos/")
    print("=" * 60)


if __name__ == "__main__":
    main()
