"""
快速测试脚本 - 生成第一个示例视频

使用官方示例首帧图测试完整的视频生成流程
"""

import asyncio
import json
from pathlib import Path

# 使用官方文档中的示例图片
EXAMPLE_IMG_URL = "https://help-static-aliyun-doc.aliyuncs.com/file-manage-files/zh-CN/20250925/wpimhv/rap.png"


def create_test_storyboard_with_example_image():
    """创建包含示例图片URL的测试分镜头"""

    # 加载已生成的分镜头
    with open('test_storyboard.json', 'r', encoding='utf-8') as f:
        storyboard = json.load(f)

    # 为每个镜头添加示例首帧图URL
    for shot in storyboard['shots']:
        shot['img_url'] = EXAMPLE_IMG_URL
        # 简化prompt，确保与示例图匹配
        shot['visual_prompt'] = "竖屏构图，说唱表演者，充满活力，高对比度，抖音风格"

    # 保存修改后的分镜头
    with open('test_storyboard_with_image.json', 'w', encoding='utf-8') as f:
        json.dump(storyboard, f, ensure_ascii=False, indent=2)

    print("✅ 已创建测试分镜头（包含示例首帧图）")
    print(f"📹 分镜头ID: {storyboard['storyboard_id']}")
    print(f"🎬 镜头数量: {storyboard['total_shots']}")
    print(f"🖼️  首帧图URL: {EXAMPLE_IMG_URL}")

    return storyboard


if __name__ == "__main__":
    print("=" * 60)
    print("🎬 生成第一个示例视频")
    print("=" * 60)
    print()

    # 创建测试分镜头
    storyboard = create_test_storyboard_with_example_image()

    print()
    print("📋 下一步:")
    print("1. 检查分镜头文件: cat test_storyboard_with_image.json")
    print("2. 运行视频生成: vidraft render test_storyboard_with_image.json")
    print()
