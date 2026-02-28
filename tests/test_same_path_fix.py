#!/usr/bin/env python
"""单元测试：验证输入输出路径相同时的修复."""

import tempfile
from pathlib import Path


async def test_normalize_same_path():
    """测试 _normalize_for_douyin 处理相同路径."""
    print("=" * 70)
    print("🧪 测试: _normalize_for_douyin 相同路径处理")
    print("=" * 70)

    try:
        from src.processors.video_assembler import VideoAssembler

        # 创建测试视频
        import subprocess
        temp_dir = Path(tempfile.mkdtemp())
        test_video = temp_dir / "test_input.mp4"

        print(f"\n1. 创建测试视频: {test_video}")
        result = subprocess.run([
            "ffmpeg", "-f", "lavfi", "-i", "color=c=black:s=720x1280:d=3",
            "-c:v", "libx264", "-t", "3", "-pix_fmt", "yuv420p",
            "-an", str(test_video), "-y"
        ], capture_output=True)

        if result.returncode != 0:
            print(f"❌ 创建测试视频失败")
            return False

        print(f"✅ 测试视频创建成功")

        # 测试相同路径的情况
        assembler = VideoAssembler()
        output_path = str(test_video)  # 输入输出相同！

        print(f"\n2. 测试相同路径处理...")
        print(f"   输入: {test_video}")
        print(f"   输出: {output_path}")
        print(f"   路径相同: {Path(test_video).resolve() == Path(output_path).resolve()}")

        try:
            result = assembler._normalize_for_douyin(str(test_video), output_path)
            print(f"✅ 成功处理相同路径")
            print(f"   结果: {result}")

            # 验证文件存在且可读
            if Path(result).exists():
                size = Path(result).stat().st_size
                print(f"   文件大小: {size} bytes")
                return True
            else:
                print(f"❌ 输出文件不存在")
                return False

        except Exception as e:
            print(f"❌ 处理失败: {e}")
            return False

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_burn_subtitles_same_path():
    """测试 burn_subtitles 处理相同路径."""
    print("\n" + "=" * 70)
    print("🧪 测试: burn_subtitles 相同路径处理")
    print("=" * 70)

    try:
        from src.processors.subtitle_generator import SubtitleGenerator

        # 创建测试视频
        import subprocess
        temp_dir = Path(tempfile.mkdtemp())
        test_video = temp_dir / "test_input.mp4"

        print(f"\n1. 创建测试视频: {test_video}")
        result = subprocess.run([
            "ffmpeg", "-f", "lavfi", "-i", "color=c=blue:s=720x1280:d=2",
            "-c:v", "libx264", "-t", "2", "-pix_fmt", "yuv420p",
            "-an", str(test_video), "-y"
        ], capture_output=True)

        if result.returncode != 0:
            print(f"❌ 创建测试视频失败")
            return False

        print(f"✅ 测试视频创建成功")

        # 创建测试字幕
        subtitle_file = temp_dir / "test.ass"
        subtitle_gen = SubtitleGenerator()
        subtitle_gen.generate_ass([
            {"duration": 2.0, "subtitle": {"text": "测试字幕", "style": "normal"}}
        ], str(subtitle_file))

        print(f"✅ 字幕文件创建成功")

        # 测试相同路径的情况
        output_path = str(test_video)  # 输入输出相同！

        print(f"\n2. 测试相同路径处理...")
        print(f"   输入: {test_video}")
        print(f"   输出: {output_path}")
        print(f"   路径相同: {Path(test_video).resolve() == Path(output_path).resolve()}")

        try:
            result = subtitle_gen.burn_subtitles(
                str(test_video),
                str(subtitle_file),
                output_path
            )
            print(f"✅ 成功处理相同路径")
            print(f"   结果: {result}")

            # 验证文件存在
            if Path(result).exists():
                size = Path(result).stat().st_size
                print(f"   文件大小: {size} bytes")
                return True
            else:
                print(f"❌ 输出文件不存在")
                return False

        except Exception as e:
            print(f"❌ 处理失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_add_subtitles_flow():
    """测试 _add_subtitles 完整流程."""
    print("\n" + "=" * 70)
    print("🧪 测试: _add_subtitles 完整流程")
    print("=" * 70)

    try:
        from src.processors.video_assembler import VideoAssembler

        # 创建测试视频
        import subprocess
        temp_dir = Path(tempfile.mkdtemp())
        test_video = temp_dir / "test_input.mp4"
        final_output = temp_dir / "final_output.mp4"

        print(f"\n1. 创建测试视频: {test_video}")
        result = subprocess.run([
            "ffmpeg", "-f", "lavfi", "-i", "color=c=green:s=720x1280:d=2",
            "-c:v", "libx264", "-t", "2", "-pix_fmt", "yuv420p",
            "-an", str(test_video), "-y"
        ], capture_output=True)

        if result.returncode != 0:
            print(f"❌ 创建测试视频失败")
            return False

        print(f"✅ 测试视频创建成功")

        assembler = VideoAssembler()
        shots = [
            {"duration": 2.0, "subtitle": {"text": "完整流程测试", "style": "normal"}}
        ]

        print(f"\n2. 测试完整字幕添加流程...")
        print(f"   输入: {test_video}")
        print(f"   输出: {final_output}")

        try:
            result = assembler._add_subtitles(
                str(test_video),
                shots,
                str(final_output)
            )
            print(f"✅ 流程执行成功")
            print(f"   结果: {result}")

            # 验证文件存在
            if Path(result).exists():
                size = Path(result).stat().st_size
                print(f"   文件大小: {size} bytes")

                # 检查视频流
                probe_result = subprocess.run([
                    "ffprobe", "-v", "quiet", "-of", "json",
                    "-show_streams", str(result)
                ], capture_output=True, text=True)

                if probe_result.returncode == 0:
                    import json
                    streams = json.loads(probe_result.stdout)
                    video_streams = [s for s in streams.get('streams', []) if s.get('codec_type') == 'video']
                    print(f"   视频流: {len(video_streams)}")

                return True
            else:
                print(f"❌ 输出文件不存在")
                return False

        except Exception as e:
            print(f"❌ 流程执行失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """主测试函数."""
    print("🎬 单元测试：相同路径修复验证\n")

    results = {}

    # 测试1: _normalize_for_douyin
    results['normalize'] = await test_normalize_same_path()

    # 测试2: burn_subtitles
    results['burn_subtitles'] = await test_burn_subtitles_same_path()

    # 测试3: 完整流程
    results['add_subtitles'] = await test_add_subtitles_flow()

    # 总结
    print("\n" + "=" * 70)
    print("📊 测试总结")
    print("=" * 70)

    for test_name, passed in results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{test_name:20s}: {status}")

    all_passed = all(results.values())
    print("\n" + "=" * 70)

    if all_passed:
        print("🎉 所有测试通过！修复成功！")
        print("\n✅ 相同路径问题已解决")
        print("✅ 可以安全生成视频了")
    else:
        print("⚠️  部分测试失败，需要检查")
        failed_tests = [name for name, passed in results.items() if not passed]
        print(f"   失败的测试: {', '.join(failed_tests)}")

    print("=" * 70)

    return all_passed


if __name__ == "__main__":
    import asyncio
    success = asyncio.run(main())
    exit(0 if success else 1)
