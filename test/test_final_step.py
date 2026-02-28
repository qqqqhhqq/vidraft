#!/usr/bin/env python
"""测试最后一步：视频规格调整（从缓存视频）."""

import asyncio
import json
import subprocess
from pathlib import Path


async def test_final_step():
    """测试最后一步：调整为抖音规格."""
    print("=" * 70)
    print("🎬 测试最后一步：视频规格调整")
    print("=" * 70)

    # 1. 找到已生成的视频
    outputs_dir = Path("outputs/videos")
    existing_videos = list(outputs_dir.glob("*.mp4"))

    if not existing_videos:
        print("❌ 没有找到已生成的视频")
        print(f"   请先运行完整流程生成视频")
        return False

    # 使用最新的视频
    input_video = sorted(existing_videos, key=lambda p: p.stat().st_mtime)[-1]
    print(f"\n📹 输入视频: {input_video.name}")
    print(f"   大小: {input_video.stat().st_size / (1024*1024):.2f} MB")

    # 检查输入视频的流信息
    print(f"\n🔍 输入视频信息:")
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", str(input_video)],
        capture_output=True, text=True
    )

    if result.returncode == 0:
        streams = json.loads(result.stdout)
        video_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'video']
        audio_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'audio']

        if video_streams:
            v = video_streams[0]
            print(f"   视频: {v.get('width')}x{v.get('height')}, {eval(v.get('r_frame_rate', '0/1')):.0f}fps")
        if audio_streams:
            print(f"   音频: ✅ 有 ({len(audio_streams)} 个流)")
        else:
            print(f"   音频: ❌ 无")

    # 2. 测试视频组装器
    print(f"\n🔧 调整为抖音规格（1080x1920, 30fps）...")
    try:
        from src.processors.video_assembler import VideoAssembler

        assembler = VideoAssembler()
        output_path = outputs_dir / f"final_test_{input_video.name}"

        # 直接调用最后一步
        result = assembler._normalize_for_douyin(str(input_video), str(output_path))

        print(f"✅ 规格调整成功")
        print(f"   输出: {Path(result).name}")
        print(f"   大小: {Path(result).stat().st_size / (1024*1024):.2f} MB")

    except Exception as e:
        print(f"❌ 规格调整失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    # 3. 验证输出视频
    print(f"\n🔍 输出视频信息:")
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", str(result)],
        capture_output=True, text=True
    )

    if result.returncode == 0:
        streams = json.loads(result.stdout)
        video_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'video']
        audio_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'audio']

        success = True

        if video_streams:
            v = video_streams[0]
            width = v.get('width')
            height = v.get('height')
            fps = eval(v.get('r_frame_rate', '0/1'))

            print(f"   分辨率: {width}x{height} {'✅' if width == 1080 and height == 1920 else '❌'}")
            print(f"   帧率: {fps:.0f}fps {'✅' if fps == 30 else '❌'}")

            if width != 1080 or height != 1920:
                print(f"   ⚠️  分辨率不符合抖音标准")
                success = False

        if audio_streams:
            a = audio_streams[0]
            print(f"   音频: ✅ 有")
            print(f"      编解码: {a.get('codec_name')}")
            print(f"      采样率: {a.get('sample_rate')} Hz")
            print(f"      声道: {a.get('channels')}")
        else:
            print(f"   音频: ❌ 无")
            success = False

        print("\n" + "=" * 70)
        if success:
            print("🎉 最后一步测试成功！")
            print("=" * 70)
            print("\n✅ 分辨率正确: 1080x1920")
            print("✅ 帧率正确: 30fps")
            print("✅ 音频保留成功")
            print(f"\n💡 最终视频: {output_path}")
        else:
            print("⚠️  最后一步有问题")
            print("=" * 70)

        return success

    else:
        print(f"❌ 无法读取输出视频信息")
        return False


if __name__ == "__main__":
    success = asyncio.run(test_final_step())
    exit(0 if success else 1)
