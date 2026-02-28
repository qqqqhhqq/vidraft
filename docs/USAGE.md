# ViDraft 使用指南

## 快速开始

### 1. 安装

```bash
# 克隆项目
git clone https://github.com/yourusername/vidraft.git
cd vidraft

# 安装依赖
pip install -e .

# 或使用poetry
poetry install
```

### 2. 配置API Key

```bash
# 方式1: 环境变量（推荐）
export DASHSCOPE_API_KEY="sk-xxxxxxxxxxxxxxxx"

# 方式2: 配置文件
vidraft config set api_key "sk-xxxxxxxxxxxxxxxx"

# 方式3: .env文件
echo "DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxx" > .env
```

### 3. 验证安装

```bash
vidraft --version
# 输出: vidraft 0.1.0

vidraft config list
# 输出当前配置
```

## 基础使用

### 方式1: 一键生成（最简单）

```bash
# 生成60秒抖音视频（默认）
vidraft generate "认知失调理论"

# 生成30秒视频
vidraft generate "社会认同原理" --duration 30

# 指定输出路径
vidraft generate "锚定效应" --output my_video.mp4
```

### 方式2: 交互式模式（推荐新手）

```bash
vidraft interactive
```

进入交互式向导：

```
? 请输入学科概念：认知失调理论
? 视频时长：
  ❯ 60秒 (标准版，适合完整讲解)
    30秒 (精简版，适合快节奏)
    15秒 (极限版，只讲一个点)
? 目标受众：
  ❯ 大学生
    职场新人
    普通大众
? 抖音风格：
  ❯ 爆款科普 (快节奏+高对比度)
    知识干货 (专业讲解)
    趣味动画 (轻松活泼)

✓ 需求分析完成
✓ 文案生成完成 (180字)
✓ 分镜头设计完成 (20个镜头)
⠧ 生成视频片段 [8/20] - 抖音9:16竖屏

🎉 抖音视频已就绪！
📹 规格: 1080x1920 (9:16) 30fps
⏱️  时长: 60秒
🎬 镜头: 20个
💾 输出: douyin_output.mp4
📝 建议标题: 为什么你死活不肯认错？
🏷️  推荐话题: #心理学 #认知科学 #自我提升
```

### 方式3: 分步生成（高级用户）

#### 第1步: 仅生成文案

```bash
# 生成文案并保存
vidraft script "认知失调理论" \
  --duration 60 \
  --output cognitive_dissonance_script.json

# 查看生成的文案
cat cognitive_dissonance_script.json | jq .
```

输出示例：
```json
{
  "script_id": "uuid",
  "title": "为什么你死活不肯认错？认知失调揭秘！",
  "total_duration": 60,
  "word_count": 180,
  "sections": [
    {
      "section_id": "s1",
      "type": "hook",
      "content": "你有没有发现，人越聪明，越难认错？",
      "duration": 3
    }
    // ... 更多章节
  ],
  "douyin_metadata": {
    "suggested_title": "为什么你死活不肯认错？",
    "hashtags": ["#心理学", "#认知科学", "#自我提升"],
    "cover_text": "认知失调\n你的大脑在撒谎"
  }
}
```

#### 第2步: 生成分镜头

```bash
# 从文案生成分镜头
vidraft storyboard cognitive_dissonance_script.json \
  --output cognitive_dissonance_storyboard.json

# 查看分镜头
cat cognitive_dissonance_storyboard.json | jq '.shots | length'
```

#### 第3步: 生成视频

```bash
# 从分镜头生成视频
vidraft render cognitive_dissonance_storyboard.json \
  --output cognitive_dissonance_video.mp4
```

## 高级功能

### 1. 抖音专用命令

```bash
# 生成话题标签
vidraft douyin tags "认知失调理论"
# 输出: #心理学 #认知科学 #自我提升 #干货分享 #科普

# 生成封面文字
vidraft douyin cover "认知失调理论"
# 输出:
# 主标题：为什么你死活不肯认错？
# 副标题：认知失调揭秘

# 查看热门话题
vidraft douyin trending --category psychology
```

### 2. 自定义参数

```bash
vidraft generate "锚定效应" \
  --duration 60 \
  --style douyin_viral \
  --audience 大学生 \
  --resolution 720P \
  --fps 30 \
  --keep-intermediate \
  --no-cache
```

### 3. 批量生成

```bash
# 从文件批量生成
cat concepts.txt | xargs -I {} vidraft generate "{}" --output "outputs/{}.mp4"

# 或使用循环
for concept in "认知失调" "锚定效应" "社会认同"; do
  vidraft generate "$concept" --duration 30 --output "${concept}.mp4"
done
```

### 4. 仅生成首帧图（用于测试）

```bash
# 不生成视频，只生成文案和分镜头
vidraft generate "认知失调" --dry-run --script-only
```

## 完整工作流示例

### 示例1: 生成心理学概念视频

```bash
#!/bin/bash
# 生成认知失调理论视频

CONCEPT="认知失调理论"
OUTPUT_DIR="./outputs/psychology"

# 创建输出目录
mkdir -p "$OUTPUT_DIR"

# 1. 生成文案
echo "📝 生成文案..."
vidraft script "$CONCEPT" \
  --duration 60 \
  --audience 大学生 \
  --style douyin_viral \
  --output "$OUTPUT_DIR/script.json"

# 2. 查看文案
echo "📄 文案预览:"
cat "$OUTPUT_DIR/script.json" | jq '.title, .word_count'

# 3. 生成分镜头
echo "🎬 设计分镜头..."
vidraft storyboard "$OUTPUT_DIR/script.json" \
  --output "$OUTPUT_DIR/storyboard.json"

# 4. 生成视频
echo "🎥 生成视频..."
vidraft render "$OUTPUT_DIR/storyboard.json" \
  --output "$OUTPUT_DIR/${CONCEPT}.mp4"

# 5. 获取元数据
echo "📊 生成元数据..."
vidraft douyin tags "$CONCEPT" > "$OUTPUT_DIR/tags.txt"
vidraft douyin cover "$CONCEPT" > "$OUTPUT_DIR/cover.txt"

echo "✅ 完成！视频已保存到: $OUTPUT_DIR/${CONCEPT}.mp4"
```

### 示例2: 生成系列视频

```bash
#!/bin/bash
# 批量生成心理学系列视频

CONCEPTS=(
  "认知失调理论"
  "锚定效应"
  "社会认同原理"
  "互惠原理"
  "稀缺效应"
)

DURATION=30  # 30秒版本

for concept in "${CONCEPTS[@]}"; do
  echo "======================================"
  echo "正在生成: $concept"
  echo "======================================"

  vidraft generate "$concept" \
    --duration $DURATION \
    --style douyin_viral \
    --audience 大学生 \
    --output "outputs/${concept}_${DURATION}s.mp4"

  echo "✅ $concept 生成完成"
  echo ""
done
```

## 输出文件说明

### 1. 视频文件

```
outputs/
├── cognitive_dissonance.mp4     # 最终视频（可直接上传抖音）
├── cognitive_dissonance_metadata.json  # 元数据
└── clips/                        # 中间文件（如果启用 --keep-intermediate）
    ├── shot_001.mp4
    ├── shot_002.mp4
    └── ...
```

### 2. 元数据文件

```json
{
  "video_title": "为什么你死活不肯认错？",
  "video_description": "3分钟看懂认知失调，别再被自己的大脑骗了！",
  "hashtags": ["#心理学", "#认知科学", "#自我提升", "#干货"],
  "cover_text": "认知失调\n你的大脑在撒谎",
  "upload_checklist": {
    "resolution": "1080x1920 ✅",
    "duration": "60秒 ✅",
    "format": "MP4 ✅",
    "file_size": "45MB ✅"
  }
}
```

## 抖音发布流程

### 1. 检查视频质量

```bash
# 使用ffprobe检查
ffprobe outputs/video.mp4

# 或使用内置检查
vidraft validate outputs/video.mp4
```

### 2. 准备发布素材

```bash
# 1. 视频文件
outputs/video.mp4

# 2. 标题（从元数据读取）
title=$(cat outputs/video_metadata.json | jq -r '.video_title')

# 3. 话题标签
hashtags=$(cat outputs/video_metadata.json | jq -r '.hashtags | join(" ")')

# 4. 封面文字
cover_text=$(cat outputs/video_metadata.json | jq -r '.cover_text')
```

### 3. 上传到抖音

```
1. 打开抖音APP → 点击"+"号
2. 选择"上传" → 选择outputs/video.mp4
3. 输入标题: 为什么你死活不肯认错？
4. 添加话题: #心理学 #认知科学 #自我提升 #干货
5. 选择封面（可选）或使用自动生成的封面
6. 点击"发布"
```

## 常见使用场景

### 场景1: 快速制作科普视频

```bash
# 1分钟制作一个科普视频
vidraft generate "为什么人会拖延？" --duration 60 --output delay.mp4
```

### 场景2: 批量制作系列内容

```bash
# 制作"每天一个心理学概念"系列
for i in {1..7}; do
  concept=$(sed -n "${i}p" concepts.txt)
  vidraft generate "$concept" --duration 30 --output "day${i}.mp4"
done
```

### 场景3: A/B测试不同标题

```bash
# 同一内容，不同时长版本
vidraft generate "认知失调" --duration 15 --output test_15s.mp4
vidraft generate "认知失调" --duration 30 --output test_30s.mp4
vidraft generate "认知失调" --duration 60 --output test_60s.mp4
```

### 场景4: 仅生成文案（人工剪辑）

```bash
# 生成文案，自己找素材剪辑
vidraft script "认知失调" --output script.json

# 提取文案文本
cat script.json | jq -r '.full_text' > script.txt

# 提取分镜头描述
cat script.json | jq -r '.sections[] | .visual_cue' > shots.txt
```

## 调试和问题排查

### 1. 查看详细日志

```bash
# 启用调试模式
vidraft --debug generate "认知失调"

# 或设置环境变量
export VIDRAFT_LOG_LEVEL=DEBUG
vidraft generate "认知失调"
```

### 2. 测试API连接

```bash
# 测试百炼LLM
vidraft test llm

# 测试万相视频生成
vidraft test video --prompt "竖屏构图，人物特写"

# 测试TTS
vidraft test tts --text "这是一个测试"
```

### 3. 清理缓存

```bash
# 清理所有缓存
vidraft cache clear

# 清理特定缓存
vidraft cache clear --type video_clips
vidraft cache clear --type scripts

# 查看缓存统计
vidraft cache stats
```

## 性能优化建议

### 1. 使用缓存

```bash
# 启用缓存（默认开启）
vidraft generate "认知失调" --cache

# 禁用缓存（强制重新生成）
vidraft generate "认知失调" --no-cache
```

### 2. 并发控制

```bash
# 设置并发数（默认5）
vidraft config set max_concurrent 10

# 生成时使用
vidraft generate "认知失调" --concurrent 10
```

### 3. 降低成本

```bash
# 使用720P而非1080P
vidraft generate "认知失调" --resolution 720P

# 使用更短的时长
vidraft generate "认知失调" --duration 30

# 使用flash模型
vidraft config set video_model wan2.6-i2v-flash
```

## 进阶技巧

### 1. 自定义Prompt模板

创建 `prompts/custom_douyin.txt`：

```
你是一个抖音科普视频制作人。请为以下概念创作视频文案：

概念：{concept}

要求：
1. 开场用提问引发好奇（黄金3秒）
2. 使用口语化表达
3. 控制在{word_count}字以内
4. 包含具体案例
5. 结尾引导点赞关注

输出JSON格式。
```

使用：
```bash
vidraft script "认知失调" --prompt-template prompts/custom_douyin.txt
```

### 2. 批量处理脚本

```bash
#!/bin/bash
# batch_generate.sh

INPUT_FILE="concepts.txt"
OUTPUT_DIR="batch_output"
LOG_FILE="batch_output.log"

mkdir -p "$OUTPUT_DIR"

echo "开始批量生成..." | tee -a "$LOG_FILE"

while IFS= read -r concept; do
  echo "$(date '+%Y-%m-%d %H:%M:%S') - 生成: $concept" | tee -a "$LOG_FILE"

  vidraft generate "$concept" \
    --duration 30 \
    --output "$OUTPUT_DIR/${concept}.mp4" \
    2>&1 | tee -a "$LOG_FILE"

  if [ $? -eq 0 ]; then
    echo "$(date '+%Y-%m-%d %H:%M:%S') - 成功: $concept" | tee -a "$LOG_FILE"
  else
    echo "$(date '+%Y-%m-%d %H:%M:%S') - 失败: $concept" | tee -a "$LOG_FILE"
  fi

  # 避免API限流
  sleep 2
done < "$INPUT_FILE"

echo "批量生成完成！" | tee -a "$LOG_FILE"
```

### 3. 集成到工作流

```python
# 在Python脚本中使用
import subprocess
import json

def generate_video(concept: str, output_path: str):
    """生成视频"""
    cmd = [
        "vidraft", "generate",
        concept,
        "--duration", "60",
        "--output", output_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        print(f"✅ 视频生成成功: {output_path}")
        return True
    else:
        print(f"❌ 失败: {result.stderr}")
        return False

# 使用示例
generate_video("认知失调理论", "outputs/cognitive_dissonance.mp4")
```

## 常见问题

### Q1: 生成的视频是横屏的，怎么改？

```bash
# 确保使用抖音默认配置
vidraft config set platform douyin
vidraft config set aspect_ratio 9:16

# 或在命令中指定
vidraft generate "认知失调" --platform douyin
```

### Q2: 视频生成失败怎么办？

```bash
# 查看详细错误信息
vidraft --debug generate "认知失调"

# 检查API Key
vidraft config list | grep api_key

# 检查缓存
vidraft cache stats
```

### Q3: 如何降低成本？

```bash
# 1. 使用720P
vidraft generate "认知失调" --resolution 720P

# 2. 缩短时长
vidraft generate "认知失调" --duration 30

# 3. 启用缓存
vidraft config set cache_enabled true

# 4. 使用flash模型
vidraft config set video_model wan2.6-i2v-flash
```

### Q4: 可以修改生成的文案吗？

```bash
# 1. 生成文案
vidraft script "认知失调" --output script.json

# 2. 手动编辑
vim script.json

# 3. 从修改后的文案生成视频
vidraft render script.json --output video.mp4
```

## 下一步

- 📖 阅读完整文档：`docs/DESIGN.md`
- 🐛 问题排查：`docs/WANXIANG_API_TROUBLESHOOTING.md`
- 💡 查看示例：`examples/`
- 🤝 贡献代码：`CONTRIBUTING.md`

## 获取帮助

```bash
# 查看帮助
vidraft --help
vidraft generate --help
vidraft douyin --help

# 版本信息
vidraft --version

# 配置信息
vidraft config list
```

---

**提示**：首次使用建议从交互式模式开始：
```bash
vidraft interactive
```
