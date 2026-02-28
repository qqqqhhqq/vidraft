#!/usr/bin/env python
"""视频合成测试脚本 - 诊断ffmpeg错误."""

import asyncio
import json
from pathlib import Path

from src.config import get_settings
from src.core.storyboard import clean_storyboard_data
from src.models import Storyboard
from src.processors.video_assembler import VideoAssembler


async def test_video_assembly():
    """测试视频合成."""
    print("=" * 70)
    print("🧪 视频合成测试")
    print("=" * 70)

    # 1. 加载缓存的视频片段
    clips_dir = Path("cache/clips")
    clip_files = list(clips_dir.glob("*.json"))

    if not clip_files:
        print("❌ 没有找到缓存的视频片段")
        print("   请先运行: python -m src.main generate \"测试\" --duration 10")
        return

    print(f"\n✅ 找到 {len(clip_files)} 个缓存片段")

    # 2. 检查缓存状态
    successful_clips = []
    for cache_file in clip_files[:5]:  # 只检查前5个
        with open(cache_file, 'r') as f:
            data = json.load(f)

        if data.get('status') == 'succeeded' and data.get('video_url'):
            successful_clips.append(data)
            print(f"  ✅ {cache_file.name}: {data.get('status')}")
        else:
            print(f"  ⚠️  {cache_file.name}: {data.get('status')}")

    if not successful_clips:
        print("\n❌ 没有成功的视频片段可以组装")
        return

    # 3. 下载视频片段
    print(f"\n📥 下载视频片段...")
    clip_paths = []
    import tempfile

    download_dir = Path(tempfile.mkdtemp()) / "downloads"
    download_dir.mkdir(parents=True)

    for i, clip_data in enumerate(successful_clips[:3]):  # 只下载3个
        print(f"  下载片段 {i+1}...")
        # 这里假设已经有下载的视频，实际使用时需要真实下载
        # 为了测试，我们创建假的视频文件
        fake_video = download_dir / f"clip_{i}.mp4"
        fake_video.touch()  # 创建空文件
        clip_paths.append(str(fake_video))

    if not clip_paths:
        print("\n❌ 没有可用的视频文件")
        return

    # 4. 测试视频组装
    print(f"\n🎬 测试视频组装...")
    print(f"   片段数: {len(clip_paths)}")

    assembler = VideoAssembler()

    # 加载storyboard（用于字幕）
    storyboard_files = list(Path("cache/storyboards").glob("*.json"))
    shots_data = None

    if storyboard_files:
        with open(storyboard_files[0], 'r') as f:
            data = json.load(f)
        cleaned_data = clean_storyboard_data(data)
        storyboard = Storyboard(**cleaned_data)

        # 准备shots数据
        shots_data = []
        for shot in storyboard.shots:
            shots_data.append({
                "duration": shot.duration,
                "subtitle": {
                    "text": shot.subtitle.text if shot.subtitle else "",
                    "style": shot.subtitle.style if shot.subtitle else "normal",
                } if shot.subtitle else None
            })

        print(f"   镜头数: {len(shots_data)}")

    # 5. 尝试组装
    import tempfile
    output_path = Path(tempfile.mkdtemp()) / "test_output.mp4"

    try:
        print(f"\n开始组装...")
        result = assembler.assemble_from_clips(
            clip_paths=clip_paths,
            audio_path=None,
            output_path=str(output_path),
            enable_subtitles=False,  # 先测试不带字幕
            shots=None,
        )
        print(f"\n✅ 组装成功: {result}")

    except Exception as e:
        print(f"\n❌ 组装失败: {e}")
        import traceback
        traceback.print_exc()

        # 诊断信息
        print(f"\n📊 诊断信息:")
        print(f"   视频片段: {len(clip_paths)}")
        print(f"   输出路径: {output_path}")

        # 检查文件是否存在
        for clip_path in clip_paths:
            p = Path(clip_path)
            if p.exists():
                size = p.stat().st_size
                print(f"   {p.name}: {size} bytes")
            else:
                print(f"   {p.name}: 文件不存在")


async def test_ffmpeg_installation():
    """测试ffmpeg安装."""
    print("\n" + "=" * 70)
    print("🔧 检查FFmpeg安装")
    print("=" * 70)

    import subprocess
    import shutil

    # 检查ffmpeg命令
    if shutil.which("ffmpeg"):
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            version = result.stdout.split('\n')[0]
            print(f"✅ FFmpeg已安装: {version}")
        else:
            print(f"⚠️  FFmpeg安装可能有问题")
    else:
        print("❌ FFmpeg未安装")
        print("\n安装方法:")
        print("  Ubuntu/Debian: sudo apt install ffmpeg")
        print("  Mac: brew install ffmpeg")
        print("  Windows: choco install ffmpeg")

    # 检查Python ffmpeg包
    try:
        import ffmpeg
        print(f"✅ ffmpeg-python包已安装")
    except ImportError:
        print(f"❌ ffmpeg-python包未安装")
        print("\n安装方法:")
        print("  pip install ffmpeg-python")


async def main():
    """主函数."""
    await test_ffmpeg_installation()
    await test_video_assembly()


if __name__ == "__main__":
    asyncio.run(main())
