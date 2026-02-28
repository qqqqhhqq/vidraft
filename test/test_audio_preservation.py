#!/usr/bin/env python
"""测试视频音频保留功能."""

import asyncio
import json
import tempfile
from pathlib import Path


async def test_audio_preservation():
    """测试视频组装过程中音频是否被保留."""
    print("=" * 70)
    print("🎵 测试视频音频保留功能")
    print("=" * 70)

    # 1. 检查缓存的 Seedance 视频
    print("\n📦 检查缓存的视频片段...")
    clips_dir = Path("cache/clips")
    cache_files = list(clips_dir.glob("*.json"))[:3]

    if not cache_files:
        print("❌ 没有缓存文件，请先生成视频")
        return False

    import subprocess
    clip_urls = []
    for cache_file in cache_files:
        with open(cache_file, 'r') as f:
            data = json.load(f)
            if data.get('status') == 'succeeded' and data.get('video_url'):
                clip_urls.append(data['video_url'])
                print(f"  ✅ {data['task_id']}: 有音频 = {data['metadata'].get('generate_audio', False)}")

    # 2. 下载一个测试视频
    if not clip_urls:
        print("❌ 没有有效的视频 URL")
        return False

    test_video = Path(tempfile.mkdtemp()) / "test_seedance.mp4"
    print(f"\n⬇️  下载测试视频: {clip_urls[0][:50]}...")

    result = subprocess.run(
        ["curl", "-L", "-s", "-o", str(test_video), "--max-time", "30", clip_urls[0]],
        capture_output=True
    )

    if result.returncode != 0:
        print(f"❌ 下载失败: {result.stderr[:100]}")
        return False

    # 3. 检查原始视频的流信息
    print(f"\n🔍 原始视频流信息...")
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", str(test_video)],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        streams_info = json.loads(result.stdout)
        video_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'video']
        audio_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'audio']

        print(f"  视频流: {len(video_streams)}")
        print(f"  音频流: {len(audio_streams)}")

        if audio_streams:
            audio = audio_streams[0]
            print(f"  音频编解码: {audio.get('codec_name')}")
            print(f"  采样率: {audio.get('sample_rate')} Hz")
            print(f"  声道数: {audio.get('channels')}")
        else:
            print("  ⚠️  原始视频没有音频流！")
    else:
        print(f"❌ ffprobe 失败: {result.stderr[:200]}")
        return False

    # 4. 测试视频组装器
    print(f"\n🔧 测试视频组装器...")

    try:
        from src.processors.video_assembler import VideoAssembler

        assembler = VideoAssembler()

        # 使用单个视频测试组装
        output_path = Path(tempfile.mkdtemp()) / "output_test.mp4"

        print(f"  组装视频（保留音频）...")
        result_path = assembler._concat_clips([str(test_video)])

        # 5. 检查输出视频的流信息
        print(f"\n🔍 输出视频流信息...")
        result = subprocess.run(
            ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", result_path],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            streams_info = json.loads(result.stdout)
            video_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'video']
            audio_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'audio']

            print(f"  视频流: {len(video_streams)}")
            print(f"  音频流: {len(audio_streams)}")

            if audio_streams:
                audio = audio_streams[0]
                print(f"  音频编解码: {audio.get('codec_name')}")
                print(f"  采样率: {audio.get('sample_rate')} Hz")
                print(f"  声道数: {audio.get('channels')}")

                print("\n✅ 音频保留成功！")
                return True
            else:
                print("\n❌ 输出视频没有音频流")
                return False
        else:
            print(f"❌ ffprobe 失败: {result.stderr[:200]}")
            return False

    except Exception as e:
        print(f"❌ 组装测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """主函数."""
    print("🎬 Vidraft 音频保留测试\n")

    success = await test_audio_preservation()

    print("\n" + "=" * 70)
    print("📊 测试总结")
    print("=" * 70)

    if success:
        print("\n✅ 音频保留功能正常")
        print("✅ Seedance 生成的视频包含音频")
        print("✅ 视频组装过程保留了音频")
        print("\n💡 现在可以生成带音频的完整视频了！")
        print("\n使用方法:")
        print("  python -m src.main generate \"概念\" --duration 30")
    else:
        print("\n❌ 音频保留存在问题")
        print("💡 建议:")
        print("  1. 检查 video_assembler.py 中的 concat 参数")
        print("  2. 确认 v=1, a=1 (不是 a=0)")
        print("  3. 查看 FFMPEG_TROUBLESHOOTING.md")


if __name__ == "__main__":
    asyncio.run(main())
