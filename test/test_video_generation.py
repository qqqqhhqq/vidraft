#!/usr/bin/env python
"""视频生成功能测试."""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.config import get_settings
from src.generators.video_client import VideoGeneratorClient


async def test_video_generation():
    """测试视频生成功能."""
    
    print("=" * 70)
    print("🎬 视频生成功能测试")
    print("=" * 70)
    
    # 显示当前配置
    settings = get_settings()
    print(f"\n⚙️  当前配置:")
    print(f"   API提供商: {settings.api_provider}")
    print(f"   视频模型: {settings.volcengine.video_model}")
    print(f"   图像模型: {settings.volcengine.image_model}")
    print(f"   水印: {settings.volcengine.watermark}")
    
    # 初始化客户端
    print(f"\n🔧 初始化客户端...")
    client = VideoGeneratorClient(cache_enabled=False)
    print(f"   提供商: {client.api_provider}")
    print(f"   模型: {client.model}")
    print(f"   基础URL: {client.base_url}")
    
    # 测试参数
    prompt = "一只可爱的橙色小猫在阳光明媚的花园里追蝴蝶，高清，电影质感，4K画质"
    duration = 5.0
    resolution = "720p"
    aspect_ratio = "16:9"
    
    print(f"\n📝 测试参数:")
    print(f"   提示词: {prompt}")
    print(f"   时长: {duration}秒")
    print(f"   分辨率: {resolution}")
    print(f"   比例: {aspect_ratio}")
    
    print(f"\n{'='*70}")
    print("步骤1: 提交视频生成任务")
    print(f"{'='*70}")
    
    try:
        # 提交任务
        result = await client.generate(
            prompt=prompt,
            duration=duration,
            resolution=resolution,
            aspect_ratio=aspect_ratio,
            use_cache=False
        )
        
        print(f"\n✅ 任务提交成功!")
        print(f"   任务ID: {result.task_id}")
        print(f"   状态: {result.status}")
        
        if result.video_url:
            print(f"   视频URL: {result.video_url[:80]}...")
            
            # 下载视频
            print(f"\n{'='*70}")
            print("步骤2: 下载视频到本地")
            print(f"{'='*70}")
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = Path(f"outputs/test_video_{timestamp}.mp4")
            
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            local_path = await client.download_video(result.video_url, str(output_path))
            
            file_size = output_path.stat().st_size / (1024 * 1024)
            
            print(f"\n✅ 视频下载成功!")
            print(f"   本地路径: {local_path}")
            print(f"   文件大小: {file_size:.2f} MB")
            
            # 验证文件
            print(f"\n{'='*70}")
            print("步骤3: 验证视频文件")
            print(f"{'='*70}")
            
            import subprocess
            try:
                file_info = subprocess.run(
                    ['file', str(local_path)],
                    capture_output=True,
                    text=True
                )
                print(f"   文件类型: {file_info.stdout.strip()}")
            except:
                print(f"   文件路径: {local_path}")
            
            print(f"\n{'='*70}")
            print("🎉 测试完成!")
            print(f"{'='*70}")
            
            print(f"\n✅ 视频生成功能正常!")
            print(f"\n📹 生成的视频:")
            print(f"   路径: {local_path}")
            print(f"   大小: {file_size:.2f} MB")
            print(f"\n💡 播放视频:")
            print(f"   ffplay {local_path}")
            print(f"   或在文件管理器中双击播放")
            
            return True
            
        else:
            print(f"\n⚠️  任务已完成但未返回视频URL")
            print(f"   元数据: {result.metadata}")
            return False
            
    except Exception as e:
        print(f"\n❌ 测试失败: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n🚀 开始测试视频生成功能...\n")
    
    success = asyncio.run(test_video_generation())
    
    print(f"\n{'='*70}")
    if success:
        print("✅ 所有测试通过!")
        print("=" * 70)
        sys.exit(0)
    else:
        print("❌ 测试失败")
        print("=" * 70)
        sys.exit(1)
