"""
Test script for full workflow - skip LLM calls and test image+video generation.
"""

import asyncio
import json
from pathlib import Path

from src.config import get_settings
from src.generators.image_client import ImageGeneratorClient
from src.generators.video_client import VideoGeneratorClient


async def test_full_workflow():
    """Test the full workflow with existing storyboard."""

    # Load existing storyboard
    storyboard_path = Path("test_storyboard.json")
    if not storyboard_path.exists():
        print(f"❌ Storyboard file not found: {storyboard_path}")
        return

    with open(storyboard_path, "r", encoding="utf-8") as f:
        storyboard_data = json.load(f)

    print(f"\n{'='*60}")
    print(f"🎬 Testing Full Workflow")
    print(f"{'='*60}")
    print(f"Shots: {storyboard_data['total_shots']}")
    print(f"Duration: {storyboard_data['total_duration']}s")
    print(f"Aspect Ratio: {storyboard_data['aspect_ratio']}\n")

    # Initialize clients
    image_client = ImageGeneratorClient(cache_enabled=True)
    video_client = VideoGeneratorClient(cache_enabled=True)

    # Step 1: Generate first frame images
    print("🖼️  Step 1: Generating first frame images...")
    shots = [{"visual_prompt": shot["visual_prompt"]} for shot in storyboard_data["shots"]]

    image_urls = await image_client.generate_for_shots(
        shots=shots,
        use_cache=True,
    )

    print(f"   Generated {len([u for u in image_urls if u])} images")

    # Step 2: Generate videos from images
    print("\n🎥 Step 2: Generating videos from images...")
    shots_with_images = []
    for i, shot in enumerate(storyboard_data["shots"]):
        shots_with_images.append({
            "visual_prompt": shot["visual_prompt"],
            "img_url": image_urls[i] if i < len(image_urls) else None,
            "duration": shot["duration"],
            "resolution": "720P",
            "aspect_ratio": "9:16",
        })

    video_results = await video_client.generate_from_shots(
        shots=shots_with_images,
        progress=None,
        use_cache=True,
    )

    successful_videos = [r for r in video_results if r.is_successful()]
    print(f"   Generated {len(successful_videos)}/{len(shots_with_images)} videos")

    # Step 3: Download videos
    print("\n📥 Step 3: Downloading videos...")
    downloads_dir = Path("outputs/clips/test_workflow")
    downloads_dir.mkdir(parents=True, exist_ok=True)

    clip_paths = []
    for i, result in enumerate(video_results):
        if result.is_successful() and result.video_url:
            clip_path = downloads_dir / f"clip_{i:03d}.mp4"
            try:
                downloaded = await video_client.download_video(
                    result.video_url, str(clip_path)
                )
                clip_paths.append(downloaded)
                print(f"   ✅ Downloaded clip {i+1}")
            except Exception as e:
                print(f"   ❌ Failed to download clip {i+1}: {e}")

    print(f"\n{'='*60}")
    print(f"✅ Workflow Complete!")
    print(f"{'='*60}")
    print(f"Generated {len(clip_paths)} video clips")
    print(f"Output directory: {downloads_dir}")

    if clip_paths:
        print(f"\nClip files:")
        for path in clip_paths:
            size_mb = path.stat().st_size / (1024 * 1024)
            print(f"  - {path.name} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    asyncio.run(test_full_workflow())
