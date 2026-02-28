#!/usr/bin/env python
"""完整视频生成管线测试（带音频验证）."""

import asyncio
import json
import subprocess
from pathlib import Path


async def verify_video_audio(video_path: str) -> bool:
    """验证视频是否包含音频."""
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", video_path],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        return False

    streams_info = json.loads(result.stdout)
    audio_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'audio']

    return len(audio_streams) > 0


async def test_full_pipeline():
    """测试完整的视频生成管线."""
    print("=" * 70)
    print("🎬 完整视频生成管线测试（带音频验证）")
    print("=" * 70)

    print("\n⚠️  此测试将生成一个15秒视频，产生API费用")
    print(f"   预计成本: ¥1-2")

    response = input("\n是否继续？(yes/no): ").strip().lower()
    if response not in ['yes', 'y', '是']:
        print("已取消")
        return False

    try:
        from src.main import WorkflowOrchestrator

        orchestrator = WorkflowOrchestrator()

        # 生成一个短视频（15秒）
        concept = "认知失调理论"
        duration = 15

        print(f"\n开始生成视频...")
        print(f"   概念: {concept}")
        print(f"   时长: {duration}秒")
        print(f"   音频: 使用 Seedance 生成的音频")

        result = await orchestrator.generate(
            concept=concept,
            duration=duration,
            platform="douyin"
        )

        output_path = result.get('output_path', '')
        print(f"\n✅ 视频生成完成: {output_path}")

        # 验证音频
        print(f"\n🔍 验证视频音频...")
        if await verify_video_audio(output_path):
            print(f"✅ 视频包含音频流")

            # 获取音频详细信息
            result = subprocess.run(
                ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", output_path],
                capture_output=True,
                text=True
            )
            streams_info = json.loads(result.stdout)
            audio_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'audio']

            if audio_streams:
                audio = audio_streams[0]
                print(f"   编解码: {audio.get('codec_name')}")
                print(f"   采样率: {audio.get('sample_rate')} Hz")
                print(f"   声道数: {audio.get('channels')}")
                print(f"   比特率: {int(audio.get('bit_rate', 0) / 1000)} kbps")

            print(f"\n{'='*70}")
            print("🎉 完美！视频生成成功且包含音频")
            print("=" * 70)
            return True
        else:
            print(f"❌ 视频没有音频流")
            return False

    except Exception as e:
        print(f"\n❌ 视频生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def quick_test():
    """快速测试 - 使用现有缓存组装视频."""
    print("\n" + "=" * 70)
    print("🚀 快速测试模式（使用缓存，零API消耗）")
    print("=" * 70)

    try:
        from src.processors.video_assembler import VideoAssembler
        from src.core.storyboard import clean_storyboard_data
        from src.models import Storyboard

        # 加载storyboard
        storyboard_files = list(Path("cache/storyboards").glob("*.json"))
        if not storyboard_files:
            print("❌ 没有找到缓存的分镜头")
            return False

        with open(storyboard_files[0], 'r') as f:
            data = json.load(f)

        cleaned_data = clean_storyboard_data(data)
        storyboard = Storyboard(**cleaned_data)

        print(f"\n✅ 加载分镜头: {storyboard.total_shots}个镜头")

        # 查找缓存视频
        from src.generators.video_client import VideoGeneratorClient
        video_client = VideoGeneratorClient(cache_enabled=True)

        shots_data = []
        for shot in storyboard.shots[:3]:  # 只用前3个镜头
            shots_data.append({
                "visual_prompt": shot.visual_prompt,
                "img_url": shot.img_url,
                "duration": shot.duration,
                "resolution": "720P",
                "aspect_ratio": "9:16"
            })

        print(f"\n🎬 生成视频片段（使用缓存）...")
        results = await video_client.generate_from_shots(shots_data, use_cache=True)

        # 下载视频
        import tempfile
        temp_dir = Path(tempfile.mkdtemp())
        clip_paths = []

        for i, result in enumerate(results):
            if result.is_successful():
                clip_path = temp_dir / f"clip_{i:03d}.mp4"
                downloaded = await video_client.download_video(result.video_url, str(clip_path))
                clip_paths.append(str(downloaded))
                print(f"  ✅ 下载片段 {i+1}")

        if not clip_paths:
            print("❌ 没有可用的视频片段")
            return False

        # 组装视频
        print(f"\n🔧 组装视频...")
        assembler = VideoAssembler()
        output_path = "outputs/videos/quick_test_with_audio.mp4"

        final_video = assembler.assemble_from_clips(
            clip_paths=clip_paths,
            audio_path=None,  # 使用 Seedance 音频
            output_path=output_path,
            enable_subtitles=False
        )

        print(f"✅ 视频组装完成: {final_video}")

        # 验证音频
        print(f"\n🔍 验证音频...")
        if await verify_video_audio(final_video):
            print(f"✅ 视频包含音频流！")

            # 获取音频信息
            result = subprocess.run(
                ["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", final_video],
                capture_output=True,
                text=True
            )
            streams_info = json.loads(result.stdout)
            audio_streams = [s for s in streams_info.get('streams', []) if s.get('codec_type') == 'audio']

            if audio_streams:
                audio = audio_streams[0]
                print(f"   编解码: {audio.get('codec_name')}")
                print(f"   采样率: {audio.get('sample_rate')} Hz")
                print(f"   声道数: {audio.get('channels')}")

            print(f"\n{'='*70}")
            print("🎉 完美！音频保留功能正常")
            print("=" * 70)
            return True
        else:
            print(f"❌ 视频没有音频流")
            return False

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """主函数."""
    print("🎬 Vidraft 完整管线测试\n")

    print("选择测试模式:")
    print("  1. 快速测试（零成本，使用缓存）")
    print("  2. 完整测试（生成新视频，~¥1-2）")

    choice = input("\n请选择 (1/2): ").strip()

    if choice == '2':
        success = await test_full_pipeline()
    else:
        success = await quick_test()

    print("\n" + "=" * 70)
    print("📊 测试总结")
    print("=" * 70)

    if success:
        print("\n✅ 所有功能正常")
        print("✅ 音频生成和保留功能已验证")
        print("\n💡 现在可以正常使用视频生成功能了！")
        print("\n使用方法:")
        print("  python -m src.main generate \"你的概念\" --duration 30")
    else:
        print("\n❌ 测试失败")
        print("💡 请查看上面的错误信息")


if __name__ == "__main__":
    asyncio.run(main())
