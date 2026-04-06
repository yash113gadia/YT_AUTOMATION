#!/usr/bin/env python3
"""
Image-to-Video using FAL.ai (free credits for new users)
"""

import requests
import base64
import time
from pathlib import Path

# === GET YOUR KEY FROM: https://fal.ai/dashboard/keys ===
API_KEY = "YOUR_FAL_KEY_HERE"
# ========================================================

INPUT_DIR = Path("baa_baa_clips/photos for video ")
OUTPUT_DIR = Path("baa_baa_clips/videos")
OUTPUT_DIR.mkdir(exist_ok=True)

SCENES = [
    ("blablaphoto1.png", "scene_01_hook.mp4",
     "Wool puppet sheep blinks slowly, subtle head tilt, stop-motion"),
    ("blablaphoto2.png", "scene_02_question.mp4",
     "Farmer puppet steps toward sheep, sheep turns head, stop-motion"),
    ("blablaphoto3.png", "scene_03_answer.mp4",
     "Sheep puppet nods proudly, wool bags shift, stop-motion"),
    ("blablaphoto4.png", "scene_04_master.mp4",
     "Gentleman puppet receives bag with nod, stop-motion"),
    ("blablaphoto5.png", "scene_05_dame.mp4",
     "Woman puppet accepts bag, flowers sway, stop-motion"),
    ("blablaphoto6.png", "scene_06_littleboy.mp4",
     "Sheep places bag at doorstep, looks around, stop-motion"),
    ("blablaphoto7.png", "scene_07_cta.mp4",
     "All puppets look at camera, happy movements, stop-motion"),
]

def image_to_base64(path: Path) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

def submit_job(image_b64: str, prompt: str) -> str:
    """Submit image-to-video job, return request ID"""
    resp = requests.post(
        "https://queue.fal.run/fal-ai/stable-video",
        headers={
            "Authorization": f"Key {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "image_url": f"data:image/png;base64,{image_b64}",
            "motion_bucket_id": 40,
            "fps": 12,
            "cond_aug": 0.02,
        }
    )
    resp.raise_for_status()
    return resp.json()["request_id"]

def poll_result(request_id: str) -> str:
    """Poll until complete, return video URL"""
    url = f"https://queue.fal.run/fal-ai/stable-video/requests/{request_id}/status"

    while True:
        resp = requests.get(url, headers={"Authorization": f"Key {API_KEY}"})
        resp.raise_for_status()
        data = resp.json()
        status = data.get("status")

        if status == "COMPLETED":
            # Get result
            result_url = f"https://queue.fal.run/fal-ai/stable-video/requests/{request_id}"
            result = requests.get(result_url, headers={"Authorization": f"Key {API_KEY}"})
            result.raise_for_status()
            return result.json()["video"]["url"]
        elif status in ["FAILED", "CANCELLED"]:
            raise Exception(f"Job failed: {data}")

        print(f"    Status: {status}...")
        time.sleep(10)

def download(url: str, path: Path):
    resp = requests.get(url)
    resp.raise_for_status()
    with open(path, "wb") as f:
        f.write(resp.content)

def main():
    print("=" * 60)
    print("BAA BAA BLACK SHEEP - FAL.ai Video Generation")
    print("=" * 60)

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
        try:
            print("  Encoding image...")
            img_b64 = image_to_base64(image_path)

            print("  Submitting job...")
            req_id = submit_job(img_b64, prompt)
            print(f"  Request ID: {req_id}")

            print("  Waiting for completion...")
            video_url = poll_result(req_id)

            print("  Downloading...")
            download(video_url, output_path)
            print(f"  [DONE] {output_path}")

        except Exception as e:
            print(f"  [ERROR] {e}")

    print("\n" + "=" * 60)
    print("Complete!")
    print("=" * 60)

if __name__ == "__main__":
    main()
