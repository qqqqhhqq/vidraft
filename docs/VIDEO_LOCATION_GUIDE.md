# 🎬 生成的视频在哪里？

## 当前已生成的视频

### ✅ 测试视频

**文件位置**: `outputs/test_video_1.mp4`  
**文件大小**: 6.82 MB  
**生成时间**: 2025-02-26 20:57  

**视频内容**:  
- 提示词: 竖屏构图，主持人惊讶的表情特写，背景是商品价格标签...
- 时长: 3秒
- 分辨率: 720p
- 模型: doubao-seedance-1-5-pro-251215

## 📂 输出目录结构

```
vidraft/
└── outputs/
    ├── test_video_1.mp4          # ✅ 测试视频（已下载）
    ├── videos/                   # 最终组装的视频
    ├── clips/                    # 视频片段（单镜头视频）
    ├── audio/                    # 音频文件
    ├── metadata/                 # 元数据JSON
    └── scripts/                  # 文案文件
```

## 🎥 如何查看视频

### 方法1: 使用命令行

```bash
# 使用ffplay播放（如果有安装）
ffplay outputs/test_video_1.mp4

# 使用vlc播放
vlc outputs/test_video_1.mp4

# 使用默认播放器
xdg-open outputs/test_video_1.mp4
```

### 方法2: 在文件管理器中打开

1. 打开文件管理器
2. 导航到: `/home/qiuhao/works/vidraft/outputs/`
3. 双击 `test_video_1.mp4` 播放

### 方法3: 复制到其他位置

```bash
# 复制到桌面
cp outputs/test_video_1.mp4 ~/Desktop/

# 复制到Documents
cp outputs/test_video_1.mp4 ~/Documents/
```

## 🚀 生成新视频

### 快速方法

```bash
# 运行示例脚本
python example_generate_video.py
```

### 完整流程

```bash
# 1. 生成视频
python -c "
import asyncio
from src.generators.video_client import VideoGeneratorClient

async def main():
    client = VideoGeneratorClient()
    
    result = await client.generate(
        prompt='你的提示词',
        duration=5.0,
        resolution='720p'
    )
    
    print(f'视频URL: {result.video_url}')
    
    # 下载视频
    local_path = await client.download_video(
        result.video_url,
        'outputs/my_video.mp4'
    )
    
    print(f'已保存: {local_path}')

asyncio.run(main())
"
```

### 使用缓存的分镜头

```python
import asyncio
import json
from src.generators.video_client import VideoGeneratorClient

async def generate_from_storyboard():
    # 加载缓存的分镜头
    with open('test_storyboard.json') as f:
        storyboard = json.load(f)
    
    client = VideoGeneratorClient()
    
    # 生成每个镜头
    for i, shot in enumerate(storyboard['shots'][:3]):
        result = await client.generate(
            prompt=shot['visual_prompt'],
            duration=float(shot['duration']),
            resolution='720p'
        )
        
        # 下载
        local_path = await client.download_video(
            result.video_url,
            f'outputs/clip_{i+1}.mp4'
        )
        
        print(f'镜头 {i+1}: {local_path}')

asyncio.run(generate_from_storyboard())
```

## 📝 重要提示

1. **视频URL有时效性**
   - 火山方舟的视频URL通常24小时后过期
   - 建议及时下载到本地

2. **存储空间**
   - 视频文件较大（通常5-10MB/秒）
   - 注意磁盘空间

3. **文件命名**
   - 建议使用有意义的文件名
   - 可以包含时间戳避免覆盖

4. **批量下载**
   - 可以编写脚本批量下载多个视频
   - 使用并发下载提高效率

## 🔧 常用命令

```bash
# 查看所有生成的视频
ls -lh outputs/*.mp4

# 查看视频文件信息
file outputs/test_video_1.mp4

# 获取视频时长（需要ffmpeg）
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 outputs/test_video_1.mp4

# 播放视频
ffplay outputs/test_video_1.mp4

# 查看视频属性
ffmpeg -i outputs/test_video_1.mp4 2>&1 | grep -E "(Duration|Video|Audio)"
```

## 💡 提示

- 视频生成完成后会返回URL，**需要手动下载**
- 可以修改代码自动下载（参考示例脚本）
- 建议定期清理 `outputs/` 目录释放空间

---

**文档更新**: 2025-02-26  
**当前测试视频**: `outputs/test_video_1.mp4` ✅
