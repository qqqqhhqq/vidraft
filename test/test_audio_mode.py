#!/usr/bin/env python
"""测试使用生成音频模式."""

import asyncio
from src.config import get_settings


async def test_audio_mode_config():
    """测试音频模式配置."""
    print("=" * 70)
    print("🧪 测试：音频生成模式配置")
    print("=" * 70)

    settings = get_settings()

    print(f"\n当前配置:")
    print(f"  use_generated_audio: {settings.video.use_generated_audio}")

    if settings.video.use_generated_audio:
        print(f"\n✅ 模式：使用Seedance生成的音频（音画同步）")
        print(f"   → 跳过TTS音频生成步骤")
        print(f"   → 直接使用视频中的音频轨道")
    else:
        print(f"\n⚙️  模式：单独生成TTS音频")
        print(f"   → 生成Seedance视频（无音频）")
        print(f"   → 使用TTS生成配音")
        print(f"   → 合并音频和视频")

    print("\n" + "=" * 70)
    print("📝 配置说明")
    print("=" * 70)
    print("""
在 config.yaml 中修改：

video:
  use_generated_audio: true   # 使用Seedance生成的音频（推荐）
  use_generated_audio: false  # 单独生成TTS音频

推荐使用 true 模式，因为：
- Seedance 支持音画同步生成
- 音效与画面自动匹配
- 简化流程，减少API调用
- 降低成本（无需单独的TTS）
    """)


async def test_workflow_simulation():
    """模拟工作流程."""
    print("\n" + "=" * 70)
    print("🎬 工作流程模拟")
    print("=" * 70)

    settings = get_settings()

    steps = [
        "1. 分析概念",
        "2. 生成文案",
        "3. 设计分镜头",
        "4. 生成首帧图",
        "5. 生成视频片段",
    ]

    if settings.video.use_generated_audio:
        steps.append("6. 组装最终视频（使用Seedance音频）")
    else:
        steps.extend([
            "6. 生成TTS配音",
            "7. 合并音频",
            "8. 组装最终视频",
        ])

    print("\n执行步骤：")
    for step in steps:
        print(f"  ✅ {step}")

    print(f"\n总步骤数: {len(steps)}")

    if settings.video.use_generated_audio:
        print(f"\n📊 优化效果:")
        print(f"  - 减少 {(len(steps) - 6) * 10} 秒处理时间")
        print(f"  - 节省 TTS API 调用")
        print(f"  - 音画更同步")


async def main():
    """主函数."""
    await test_audio_mode_config()
    await test_workflow_simulation()

    print("\n" + "=" * 70)
    print("✅ 配置完成！可以开始生成视频了")
    print("=" * 70)
    print("\n使用方法:")
    print("  python -m src.main generate \"你的概念\" --duration 30")
    print()


if __name__ == "__main__":
    asyncio.run(main())
