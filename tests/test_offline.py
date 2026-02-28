#!/usr/bin/env python
"""离线测试脚本 - 使用缓存数据，零API消耗."""

import asyncio
import json
from pathlib import Path

from src.config import get_settings
from src.core.storyboard import clean_storyboard_data
from src.models import Storyboard
from src.processors.video_assembler import VideoAssembler
from src.processors.subtitle_generator import SubtitleGenerator


class OfflineTestMode:
    """离线测试模式 - 使用缓存数据，不调用任何API."""

    def __init__(self):
        """初始化离线测试模式."""
        self.settings = get_settings()
        self.cache_dir = Path("cache")

    def load_cached_script(self) -> dict:
        """加载缓存的文案."""
        script_files = list((self.cache_dir / "scripts").glob("*.json"))
        if script_files:
            with open(script_files[0], 'r', encoding='utf-8') as f:
                return json.load(f)
        return None

    def load_cached_storyboard(self) -> Storyboard:
        """加载缓存的分镜头."""
        storyboard_files = list((self.cache_dir / "storyboards").glob("*.json"))
        if storyboard_files:
            with open(storyboard_files[0], 'r', encoding='utf-8') as f:
                data = json.load(f)
            cleaned_data = clean_storyboard_data(data)
            return Storyboard(**cleaned_data)
        return None

    def get_cached_video_count(self) -> int:
        """获取缓存的视频数量."""
        clips_dir = self.cache_dir / "clips"
        return len(list(clips_dir.glob("*.json")))

    def test_subtitle_generation(self, storyboard: Storyboard) -> bool:
        """测试字幕生成（本地，无API调用）."""
        print("\n📝 测试字幕生成...")

        try:
            subtitle_gen = SubtitleGenerator()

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

            import tempfile
            temp_dir = Path(tempfile.mkdtemp())
            subtitle_file = temp_dir / "test.ass"

            subtitle_gen.generate_ass(shots_data, str(subtitle_file))

            with open(subtitle_file, 'r', encoding='utf-8') as f:
                content = f.read()

            print(f"✅ 字幕生成成功")
            print(f"   文件大小: {len(content)} 字符")
            print(f"   字幕行数: {len(content.splitlines())}")
            return True

        except Exception as e:
            print(f"❌ 字幕生成失败: {e}")
            return False

    def test_video_assembler_init(self) -> bool:
        """测试视频组装器初始化（本地，无API调用）."""
        print("\n🎬 测试视频组装器初始化...")

        try:
            assembler = VideoAssembler()
            print(f"✅ VideoAssembler 初始化成功")
            print(f"   输出规格: {assembler.douyin_specs.resolution}")
            return True
        except Exception as e:
            print(f"❌ VideoAssembler 初始化失败: {e}")
            return False

    def test_storyboard_loading(self) -> bool:
        """测试分镜头加载（本地，无API调用）."""
        print("\n🎞️  测试分镜头加载...")

        try:
            storyboard = self.load_cached_storyboard()
            if not storyboard:
                print(f"⚠️  没有找到缓存的分镜头")
                return False

            print(f"✅ 分镜头加载成功")
            print(f"   总镜头数: {storyboard.total_shots}")
            print(f"   总时长: {storyboard.total_duration}秒")
            print(f"   画面比例: {storyboard.aspect_ratio}")

            # 显示前3个镜头
            for i, shot in enumerate(storyboard.shots[:3], 1):
                print(f"\n   镜头 {i}:")
                print(f"     ID: {shot.shot_id}")
                print(f"     时长: {shot.duration}秒")
                print(f"     类型: {shot.shot_type}")
                if shot.subtitle:
                    print(f"     字幕: {shot.subtitle.text[:30]}...")

            return True

        except Exception as e:
            print(f"❌ 分镜头加载失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def test_cache_health(self) -> bool:
        """测试缓存健康状态."""
        print("\n💾 测试缓存状态...")

        try:
            # 检查各个缓存目录
            cache_info = {
                "scripts": self.cache_dir / "scripts",
                "storyboards": self.cache_dir / "storyboards",
                "clips": self.cache_dir / "clips",
                "images": self.cache_dir / "images",
            }

            print(f"\n缓存统计:")
            total_files = 0
            for name, path in cache_info.items():
                if path.exists():
                    count = len(list(path.glob("*.json")))
                    total_files += count
                    print(f"  {name}: {count} 个文件")
                else:
                    print(f"  {name}: 目录不存在")

            print(f"\n✅ 总计: {total_files} 个缓存文件")

            # 检查缓存文件
            clips_dir = self.cache_dir / "clips"
            if clips_dir.exists():
                clip_files = list(clips_dir.glob("*.json"))[:3]
                print(f"\n视频缓存示例:")
                for clip_file in clip_files:
                    with open(clip_file, 'r') as f:
                        data = json.load(f)
                    status = data.get('status', 'unknown')
                    has_video = '✅' if data.get('video_url') else '❌'
                    print(f"  {clip_file.name}: {status} {has_video}")

            return True

        except Exception as e:
            print(f"❌ 缓存检查失败: {e}")
            return False

    def run_all_tests(self) -> dict:
        """运行所有离线测试."""
        print("=" * 70)
        print("🧪 离线测试模式 - 零API消耗")
        print("=" * 70)

        results = {}

        # 测试1: 缓存健康
        results["缓存健康"] = self.test_cache_health()

        # 测试2: 分镜头加载
        storyboard = self.load_cached_storyboard()
        if storyboard:
            results["分镜头加载"] = self.test_storyboard_loading()

            # 测试3: 字幕生成
            results["字幕生成"] = self.test_subtitle_generation(storyboard)

        # 测试4: 视频组装器
        results["视频组装器"] = self.test_video_assembler_init()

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
        print(f"\n💰 节省的API调用: ")
        print(f"  - LLM API: ~6次调用（文案+分镜头）")
        print(f"  - 图像生成: ~{storyboard.total_shots if storyboard else 0}次调用")
        print(f"  - 视频生成: ~{storyboard.total_shots if storyboard else 0}次调用")
        print(f"  - TTS API: ~{storyboard.total_shots if storyboard else 0}次调用")
        print(f"\n🎉 使用缓存数据进行开发和测试，零成本！")

        return results


async def main():
    """主函数."""
    test_mode = OfflineTestMode()
    test_mode.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
