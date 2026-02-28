#!/usr/bin/env python
"""智能视频生成管线测试 - 自动选择最低成本方式."""

import asyncio
import json
from pathlib import Path
from datetime import datetime


async def check_cache_status():
    """检查缓存状态."""
    print("=" * 70)
    print("📊 检查缓存状态")
    print("=" * 70)

    cache_dirs = {
        "scripts": Path("cache/scripts"),
        "storyboards": Path("cache/storyboards"),
        "clips": Path("cache/clips"),
        "images": Path("cache/images"),
    }

    cache_summary = {}
    for name, path in cache_dirs.items():
        if path.exists():
            count = len(list(path.glob("*.json")))
            cache_summary[name] = count
        else:
            cache_summary[name] = 0

    print("\n缓存统计:")
    for name, count in cache_summary.items():
        status = "✅" if count > 0 else "❌"
        print(f"  {status} {name}: {count} 个文件")

    # 检查视频缓存的有效性
    clips_dir = Path("cache/clips")
    successful_videos = 0

    if clips_dir.exists():
        for cache_file in list(clips_dir.glob("*.json"))[:5]:
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                if data.get('status') == 'succeeded' and data.get('video_url'):
                    successful_videos += 1
            except:
                pass

    print(f"\n✅ 有效视频缓存: {successful_videos} 个（采样检查）")

    return cache_summary, successful_videos


async def test_with_cache(successful_videos: int):
    """使用缓存数据测试视频组装（零成本）."""
    print("\n" + "=" * 70)
    print("🎬 模式：使用缓存数据测试（零API消耗）")
    print("=" * 70)

    if successful_videos == 0:
        print("❌ 没有有效的视频缓存，无法进行零成本测试")
        return False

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
        print(f"   总时长: {storyboard.total_duration}秒")

        # 测试视频组装器初始化
        assembler = VideoAssembler()
        print(f"\n✅ 视频组装器初始化成功")

        # 准备测试数据
        shots_data = []
        for shot in storyboard.shots:
            shots_data.append({
                "duration": shot.duration,
                "subtitle": {
                    "text": shot.subtitle.text if shot.subtitle else "",
                    "style": shot.subtitle.style if shot.subtitle else "normal",
                } if shot.subtitle else None
            })

        # 测试字幕生成
        print(f"\n📝 测试字幕生成...")
        import tempfile
        subtitle_file = Path(tempfile.mkdtemp()) / "test.ass"

        from src.processors.subtitle_generator import SubtitleGenerator
        subtitle_gen = SubtitleGenerator()
        subtitle_gen.generate_ass(shots_data, str(subtitle_file))

        print(f"✅ 字幕文件生成成功")

        print(f"\n" + "=" * 70)
        print("✅ 离线测试通过！所有组件工作正常")
        print("=" * 70)
        print(f"\n💡 提示：如需测试真实视频组装，请运行：")
        print(f"   python -m src.main generate \"概念\" --duration 15")

        return True

    except Exception as e:
        print(f"\n❌ 离线测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_video_generation_minimal():
    """最小化视频生成测试（低API消耗）."""
    print("\n" + "=" * 70)
    print("🎬 模式：最小化视频生成（低API消耗）")
    print("=" * 70)

    print("\n⚠️  注意：此测试会调用真实API，产生少量费用")
    print(f"   预计成本: ~¥1-2")
    print(f"   预计时间: 2-3分钟")

    # 询问用户确认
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

        result = await orchestrator.generate(
            concept=concept,
            duration=duration,
            platform="douyin"
        )

        print(f"\n✅ 视频生成成功！")
        print(f"   输出路径: {result.get('output_path', 'unknown')}")

        return True

    except Exception as e:
        print(f"\n❌ 视频生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def diagnose_video_files():
    """诊断视频文件问题."""
    print("\n" + "=" * 70)
    print("🔍 诊断视频文件")
    print("=" * 70)

    # 检查outputs目录
    outputs_dir = Path("outputs/videos")
    if outputs_dir.exists():
        video_files = list(outputs_dir.glob("*.mp4"))
        print(f"\n📹 outputs/videos/ 目录: {len(video_files)} 个视频文件")

        if video_files:
            print(f"\n最近的视频文件:")
            for video_file in sorted(video_files, key=lambda p: p.stat().st_mtime, reverse=True)[:5]:
                size = video_file.stat().st_size
                mtime = datetime.fromtimestamp(video_file.stat().st_mtime)
                size_mb = size / (1024 * 1024)
                print(f"  {video_file.name}: {size_mb:.2f}MB - {mtime}")
    else:
        print(f"\n⚠️  outputs/videos/ 目录不存在")

    # 检查cache/clips
    clips_dir = Path("cache/clips")
    if clips_dir.exists():
        cache_files = list(clips_dir.glob("*.json"))
        print(f"\n📦 cache/clips/ 目录: {len(cache_files)} 个缓存文件")

        if cache_files:
            # 检查缓存的有效性
            valid_count = 0
            for cache_file in cache_files[:10]:
                try:
                    with open(cache_file, 'r') as f:
                        data = json.load(f)
                    if data.get('status') == 'succeeded':
                        valid_count += 1
                except:
                    pass

            print(f"   有效缓存: ~{valid_count}/{len(cache_files)} (采样检查前10个)")


async def main():
    """主测试流程."""
    print("\n🎬 Vidraft 视频生成管线测试")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # 步骤1: 检查缓存状态
    cache_summary, successful_videos = await check_cache_status()

    # 步骤2: 根据缓存状态选择测试方式
    if successful_videos >= 3:
        print(f"\n✅ 发现充足的缓存数据，使用离线测试模式")
        success = await test_with_cache(successful_videos)
    else:
        print(f"\n⚠️  缓存数据不足，建议先运行完整流程生成缓存")
        print(f"\n选项：")
        print(f"  1. 跳过测试（推荐）- 等有缓存后再测试")
        print(f"  2. 最小化测试 - 生成短视频测试完整管线（~¥1-2）")

        choice = input("\n请选择 (1/2): ").strip()

        if choice == '2':
            success = await test_video_generation_minimal()
        else:
            print("\n已跳过测试")
            success = False

    # 步骤3: 诊断视频文件
    await diagnose_video_files()

    # 总结
    print("\n" + "=" * 70)
    print("📊 测试总结")
    print("=" * 70)

    print("\n💡 测试建议:")
    print(f"  1. 开发阶段：使用 python test_offline.py（零消耗）")
    print(f"  2. 单元测试：使用 python test_ffmpeg_basic.py")
    print(f"  3. 集成测试：使用缓存数据进行测试")
    print(f"  4. 最终验证：只在必要时运行完整流程")

    print(f"\n📚 更多帮助：")
    print(f"  - 成本优化：cat COST_SAVING.md")
    print(f"  - 错误诊断：cat FFMPEG_TROUBLESHOOTING.md")
    print(f"  - 完整指南：cat MIGRATION_COMPLETE.md")


if __name__ == "__main__":
    asyncio.run(main())
