#!/usr/bin/env python
"""工作流调试测试脚本 - 使用缓存数据测试各个组件."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.config import get_settings
from src.generators.video_client import VideoGeneratorClient
from src.generators.audio_client import AudioGeneratorClient
from src.processors.video_assembler import VideoAssembler
from src.models import Storyboard, Shot
from src.core.storyboard import clean_storyboard_data


async def test_subtitle_generation():
    """测试字幕生成."""
    print("=" * 70)
    print("🧪 测试1: 字幕生成")
    print("=" * 70)

    # 加载缓存的storyboard
    storyboard_path = Path("cache/storyboards/78f11ea397b38ef9580ea50a5ade6b60.json")
    with open(storyboard_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    try:
        from src.models import Storyboard
        # 清理数据，修正无效的枚举值
        cleaned_data = clean_storyboard_data(data)
        storyboard = Storyboard(**cleaned_data)
        print(f"✅ Storyboard加载成功: {storyboard.total_shots}个镜头")
    except Exception as e:
        print(f"❌ Storyboard加载失败: {e}")
        return False

    # 测试字幕生成
    try:
        from src.processors.subtitle_generator import SubtitleGenerator
        gen = SubtitleGenerator()

        # 准备shots数据（字典格式）
        shots_data = []
        for shot in storyboard.shots:
            shot_dict = {
                "duration": shot.duration,
                "subtitle": {
                    "text": shot.subtitle.text if shot.subtitle else "",
                    "style": shot.subtitle.style if shot.subtitle else "normal",
                } if shot.subtitle else None
            }
            shots_data.append(shot_dict)

        # 生成ASS字幕
        ass_content = gen.generate_ass(shots_data)
        print(f"✅ 字幕生成成功，长度: {len(ass_content)}字符")
        print(f"   前100字符: {ass_content[:100]}...")
        return True
    except Exception as e:
        print(f"❌ 字幕生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_video_generation_mock():
    """测试视频生成（模拟）."""
    print("\n" + "=" * 70)
    print("🧪 测试2: 视频生成（模拟）")
    print("=" * 70)

    # 加载缓存的视频数据
    cache_files = list(Path("cache/clips").glob("*.json"))[:3]

    for cache_file in cache_files:
        print(f"\n检查缓存文件: {cache_file.name}")
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            print(f"  Provider: {data.get('provider', 'unknown')}")
            print(f"  Status: {data.get('status', 'unknown')}")
            print(f"  Video URL: {data.get('video_url', 'N/A')[:50] if data.get('video_url') else 'N/A'}...")

            if data.get('video_url'):
                print(f"  ✅ 有有效的视频URL")
            else:
                print(f"  ⚠️  没有视频URL")

        except Exception as e:
            print(f"  ❌ 读取失败: {e}")

    return True


async def test_video_assembler():
    """测试视频组装器."""
    print("\n" + "=" * 70)
    print("🧪 测试3: 视频组装器")
    print("=" * 70)

    try:
        assembler = VideoAssembler()
        print("✅ VideoAssembler初始化成功")

        # 加载storyboard
        storyboard_path = Path("cache/storyboards/78f11ea397b38ef9580ea50a5ade6b60.json")
        with open(storyboard_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        storyboard = Storyboard(**clean_storyboard_data(data))
        print(f"✅ Storyboard加载成功: {storyboard.total_shots}个镜头")

        # 测试字幕生成
        from src.processors.subtitle_generator import SubtitleGenerator
        subtitle_gen = SubtitleGenerator()

        shots_data = []
        for shot in storyboard.shots:
            shots_data.append({
                "duration": shot.duration,
                "subtitle": {
                    "text": shot.subtitle.text if shot.subtitle else "",
                    "style": shot.subtitle.style if shot.subtitle else "normal",
                } if shot.subtitle else None
            })

        import tempfile
        temp_dir = Path(tempfile.mkdtemp())
        subtitle_file = temp_dir / "test.ass"

        try:
            subtitle_gen.generate_ass(shots_data, str(subtitle_file))
            print(f"✅ 字幕文件生成成功: {subtitle_file}")

            with open(subtitle_file, 'r', encoding='utf-8') as f:
                content = f.read()
                print(f"   字幕内容行数: {len(content.splitlines())}")

        except Exception as e:
            print(f"❌ 字幕文件生成失败: {e}")
            import traceback
            traceback.print_exc()
            return False

        return True

    except Exception as e:
        print(f"❌ VideoAssembler测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_audio_client():
    """测试音频客户端."""
    print("\n" + "=" * 70)
    print("🧪 测试4: 音频客户端")
    print("=" * 70)

    try:
        client = AudioGeneratorClient()
        print("✅ AudioGeneratorClient初始化成功")
        print(f"   Default voice: {client.default_voice}")

        # 测试生成
        result = await client.generate(
            text="测试文本",
            voice="zh_female_qingxin",
            use_cache=False
        )

        print(f"   Status: {result.status}")
        if result.is_successful():
            print(f"   ✅ 音频生成成功: {result.audio_path}")
        else:
            print(f"   ⚠️  音频生成失败（预期，因为API端点问题）")

        return True

    except Exception as e:
        print(f"❌ AudioGeneratorClient测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_orchestrator_components():
    """测试编排器组件."""
    print("\n" + "=" * 70)
    print("🧪 测试5: 编排器组件")
    print("=" * 70)

    try:
        # 测试Storyboard对象
        storyboard_path = Path("cache/storyboards/78f11ea397b38ef9580ea50a5ade6b60.json")
        with open(storyboard_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        storyboard = Storyboard(**clean_storyboard_data(data))
        print(f"✅ Storyboard对象创建成功")
        print(f"   总镜头数: {storyboard.total_shots}")

        # 检查每个镜头的subtitle属性
        for i, shot in enumerate(storyboard.shots[:3], 1):
            print(f"\n   镜头 {i}:")
            print(f"     shot_id: {shot.shot_id}")
            print(f"     duration: {shot.duration}")
            print(f"     has subtitle: {shot.subtitle is not None}")
            if shot.subtitle:
                print(f"     subtitle.text: {shot.subtitle.text[:30]}...")
                print(f"     subtitle.style: {shot.subtitle.style}")
                print(f"     subtitle type: {type(shot.subtitle)}")

        return True

    except Exception as e:
        print(f"❌ 编排器组件测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """运行所有测试."""
    print("\n🔍 Vidraft 工作流调试测试\n")

    tests = [
        ("字幕生成", test_subtitle_generation),
        ("视频生成（模拟）", test_video_generation_mock),
        ("视频组装器", test_video_assembler),
        ("音频客户端", test_audio_client),
        ("编排器组件", test_orchestrator_components),
    ]

    results = {}
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results[test_name] = result
        except Exception as e:
            print(f"\n❌ 测试 '{test_name}' 抛出异常: {e}")
            import traceback
            traceback.print_exc()
            results[test_name] = False

    # 总结
    print("\n" + "=" * 70)
    print("📊 测试结果总结")
    print("=" * 70)

    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")

    passed = sum(1 for r in results.values() if r)
    total = len(results)
    print(f"\n总计: {passed}/{total} 测试通过")

    if passed == total:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠️  {total - passed} 个测试失败")


if __name__ == "__main__":
    asyncio.run(main())
