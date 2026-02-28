#!/usr/bin/env python
"""测试最后一步：使用带音频的缓存视频."""

import asyncio
import json
import subprocess
import tempfile
from pathlib import Path


async def test_with_cached_video():
    """使用缓存的 Seedance 视频测试."""
    print("=" * 70)
    print("🎬 测试最后一步：使用带音频的视频")
    print("=" * 70)

    # 1. 从缓存获取视频 URL
    clips_dir = Path("cache/clips")
    cache_files = list(clips_dir.glob("*.json"))

    if not cache_files:
        print("❌ 没有缓存文件")
        return False

    # 找一个成功的缓存
    video_url = None
    for cache_file in cache_files[:3]:
        with open(cache_file, 'r') as f:
            data = json.load(f)
            if data.get('status') == 'succeeded' and data.get('video_url'):
                video_url = data['video_url']
                print(f"\n📦 使用缓存: {data['task_id']}")
                print(f"   generate_audio: {data['metadata'].get('generate_audio', False)}")
                break

    if not video_url:
        print("❌ 没有有效的视频 URL")
        return False

    # 2. 下载视频
    temp_dir = Path(tempfile.mkdtemp())
    input_video = temp_dir / "seedance_input.mp4"

    print(f"\n⬇️  下载视频...")
    result = subprocess.run([
        "curl", "-L", "-s", "-o", str(input_video),
        "--max-time", "30", video_url
    ], capture_output=True)

    if result.returncode != 0:
        print(f"❌ 下载失败")
        return False

    print(f"✅ 下载成功: {input_video.stat().st_size / (1024*1024):.2f} MB")

    # 3. 检查输入视频
    print(f"\n🔍 输入视频信息:")
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", str(input_video)],
        capture_output=True, text=True
    )

    if result.returncode != 0:
        print(f"❌ 无法读取视频信息")
        return False

    streams = json.loads(result.stdout)
    video_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'video']
    audio_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'audio']

    if video_streams:
        v = video_streams[0]
        print(f"   视频: {v.get('width')}x{v.get('height')}, {eval(v.get('r_frame_rate', '0/1')):.0f}fps")

    if audio_streams:
        a = audio_streams[0]
        print(f"   音频: ✅ {a.get('codec_name')}, {a.get('sample_rate')}Hz, {a.get('channels')}ch")
    else:
        print(f"   音频: ❌ 无")
        return False

    # 4. 测试规格调整
    print(f"\n🔧 调整为抖音规格（1080x1920, 30fps）...")

    from src.processors.video_assembler import VideoAssembler
    assembler = VideoAssembler()
    output_path = temp_dir / "output_douyin.mp4"

    try:
        result = assembler._normalize_for_douyin(str(input_video), str(output_path))
        print(f"✅ 规格调整成功")
        print(f"   大小: {Path(result).stat().st_size / (1024*1024):.2f} MB")

    except Exception as e:
        print(f"❌ 失败: {e}")
        return False

    # 5. 验证输出
    print(f"\n🔍 输出视频信息:")
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", str(result)],
        capture_output=True, text=True
    )

    if result.returncode != 0:
        print(f"❌ 无法读取输出")
        return False

    streams = json.loads(result.stdout)
    video_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'video']
    audio_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'audio']

    success = True

    if video_streams:
        v = video_streams[0]
        width = v.get('width')
        height = v.get('height')
        fps = eval(v.get('r_frame_rate', '0/1'))

        res_ok = width == 1080 and height == 1920
        fps_ok = abs(fps - 30) < 1

        print(f"   分辨率: {width}x{height} {'✅' if res_ok else '❌'}")
        print(f"   帧率: {fps:.0f}fps {'✅' if fps_ok else '❌'}")

        if not res_ok or not fps_ok:
            success = False

    if audio_streams:
        a = audio_streams[0]
        print(f"   音频: ✅ 保留成功")
        print(f"      编解码: {a.get('codec_name')}")
        print(f"      采样率: {a.get('sample_rate')} Hz")
        print(f"      声道: {a.get('channels')}")
        bit_rate = a.get('bit_rate')
        if bit_rate:
            print(f"      比特率: {int(bit_rate) / 1000:.0f} kbps")
    else:
        print(f"   音频: ❌ 丢失")
        success = False

    print("\n" + "=" * 70)
    if success:
        print("🎉 最后一步测试成功！")
        print("=" * 70)
        print("\n✅ 分辨率正确: 1080x1920")
        print("✅ 帧率正确: 30fps")
        print("✅ 音频保留成功")
        print("\n💡 完整流程可以正常工作了！")
    else:
        print("⚠️  部分检查未通过")
        print("=" * 70)

    return success


if __name__ == "__main__":
    success = asyncio.run(test_with_cached_video())
    exit(0 if success else 1)
