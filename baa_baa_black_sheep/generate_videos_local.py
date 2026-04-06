#!/usr/bin/env python3
"""
Local Image-to-Video using Stable Video Diffusion on Apple Silicon
Optimized for 8GB RAM M2 Mac
"""

import torch
from diffusers import StableVideoDiffusionPipeline
from diffusers.utils import load_image, export_to_video
from pathlib import Path
import gc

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

def main():
    print("=" * 60)
    print("LOCAL SVD - Stable Video Diffusion on M2")
    print("=" * 60)
    print("Note: This will be slow on 8GB RAM. Be patient.")
    print("=" * 60)

    # Check for MPS (Metal) support
    if torch.backends.mps.is_available():
        device = "mps"
        print("Using Apple Metal (MPS) acceleration")
    else:
        device = "cpu"
        print("Warning: MPS not available, using CPU (very slow)")

    print("\nLoading model (this takes a few minutes first time)...")

    # Load with memory optimizations
    pipe = StableVideoDiffusionPipeline.from_pretrained(
        "stabilityai/stable-video-diffusion-img2vid",
        torch_dtype=torch.float16,
        variant="fp16",
    )

    # Memory optimizations for 8GB
    pipe.enable_model_cpu_offload()
    pipe.enable_vae_slicing()
    pipe.enable_vae_tiling()

    pipe = pipe.to(device)

    print("Model loaded!\n")

    for input_file, output_file in SCENES:
        image_path = INPUT_DIR / input_file
        output_path = OUTPUT_DIR / output_file

        if not image_path.exists():
            print(f"[SKIP] {input_file} not found")
            continue
        if output_path.exists():
            print(f"[SKIP] {output_file} already exists")
            continue

        print(f"[{input_file}]")
        try:
            # Load and resize image (smaller = less memory)
            print("  Loading image...")
            image = load_image(str(image_path))
            image = image.resize((512, 912))  # 9:16 aspect, reduced size

            # Generate
            print("  Generating video (this takes 5-15 min per clip)...")
            gc.collect()
            torch.mps.empty_cache() if device == "mps" else None

            frames = pipe(
                image,
                decode_chunk_size=2,  # Lower = less memory
                num_frames=14,  # Fewer frames = less memory
                motion_bucket_id=40,  # Lower = subtle motion
                fps=7,
            ).frames[0]

            # Save
            print("  Saving video...")
            export_to_video(frames, str(output_path), fps=7)
            print(f"  [DONE] {output_path}")

            # Clear memory
            del frames
            gc.collect()

        except Exception as e:
            print(f"  [ERROR] {e}")

    print("\n" + "=" * 60)
    print("Complete!")
    print("=" * 60)

if __name__ == "__main__":
    main()
