#!/usr/bin/env python
"""简化的ffmpeg测试."""

import subprocess
import tempfile
from pathlib import Path


def test_ffmpeg_basic():
    """测试基本的ffmpeg功能."""
    print("=" * 70)
    print("🧪 FFmpeg基本功能测试")
    print("=" * 70)

    # 1. 检查ffmpeg版本
    result = subprocess.run(
        ["ffmpeg", "-version"],
        capture_output=True,
        text=True
    )
    print(f"\n✅ FFmpeg版本: {result.stdout.split(chr(10))[0]}")

    # 2. 创建测试视频（1秒黑屏）
    print(f"\n📹 创建测试视频...")
    temp_dir = Path(tempfile.mkdtemp())
    test_video = temp_dir / "test.mp4"

    cmd = [
        "ffmpeg",
        "-f", "lavfi",
        "-i", "color=c=black:s=720x1280:d=1",
        "-c:v", "libx264",
        "-t", "1",
        "-pix_fmt", "yuv420p",
        str(test_video),
        "-y"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        size = test_video.stat().st_size
        print(f"✅ 测试视频创建成功: {size} bytes")
    else:
        print(f"❌ 创建测试视频失败:")
        print(f"   stderr: {result.stderr[:200]}")
        return False

    # 3. 测试视频拼接
    print(f"\n🔗 测试视频拼接...")
    concat_file = temp_dir / "concat.txt"
    output_video = temp_dir / "output.mp4"

    # 创建concat列表（同一个视频两次）
    with open(concat_file, "w") as f:
        f.write(f"file '{test_video.resolve()}'\n")
        f.write(f"file '{test_video.resolve()}'\n")

    cmd = [
        "ffmpeg",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        str(output_video),
        "-y"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        size = output_video.stat().st_size
        print(f"✅ 视频拼接成功: {size} bytes")
        print(f"   输入: 1秒 × 2 = 2秒")
        return True
    else:
        print(f"❌ 视频拼接失败:")
        print(f"   stderr: {result.stderr[:500]}")
        return False


def test_python_ffmpeg():
    """测试ffmpeg-python包."""
    print("\n" + "=" * 70)
    print("🧪 ffmpeg-python包测试")
    print("=" * 70)

    try:
        import ffmpeg
        print(f"✅ ffmpeg-python已安装")

        # 测试基本功能
        temp_dir = Path(tempfile.mkdtemp())
        output_video = temp_dir / "test2.mp4"

        try:
            (
                ffmpeg
                .input("testsrc=duration=1:size=720x1280:rate=30", f="lavfi")
                .output(str(output_video), vcodec="libx264", t=1)
                .run(overwrite_output=True, capture_stdout=True, capture_stderr=True)
            )

            if output_video.exists():
                size = output_video.stat().st_size
                print(f"✅ ffmpeg-python测试成功: {size} bytes")
                return True
            else:
                print(f"❌ 输出文件不存在")
                return False

        except Exception as e:
            print(f"❌ ffmpeg-python测试失败: {e}")
            return False

    except ImportError as e:
        print(f"❌ ffmpeg-python未安装: {e}")
        return False


def main():
    """主函数."""
    results = []

    # 测试1: FFmpeg基本功能
    results.append(("FFmpeg基本功能", test_ffmpeg_basic()))

    # 测试2: ffmpeg-python
    results.append(("ffmpeg-python", test_python_ffmpeg()))

    # 总结
    print("\n" + "=" * 70)
    print("📊 测试结果")
    print("=" * 70)

    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")

    passed = sum(1 for _, r in results if r)
    total = len(results)
    print(f"\n总计: {passed}/{total} 测试通过")

    if passed == total:
        print("\n🎉 FFmpeg工作正常，可以开始组装视频了！")
    else:
        print("\n⚠️  请先修复FFmpeg问题")


if __name__ == "__main__":
    main()
