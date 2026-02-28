# ViDraft 使用指南 - 完整工作流

## 目录

1. [快速开始](#快速开始)
2. [配置设置](#配置设置)
3. [生成工作流](#生成工作流)
4. [命令参考](#命令参考)
5. [常见问题](#常见问题)

## 快速开始

### 安装

```bash
# 克隆仓库
git clone https://github.com/yourname/vidraft.git
cd vidraft

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -e .

# 配置API密钥
cp .env.example .env
# 编辑 .env 文件，添加 BAILIAN_API_KEY
```

### 验证安装

```bash
vidraft --version
# 输出: vidraft, version 0.1.0

vidraft config list
# 应显示完整的配置信息
```

## 配置设置

### API密钥配置

创建 `.env` 文件：

```bash
# 百炼平台配置
BAILIAN_API_KEY=your_api_key_here

# 可选配置
VIDRAFT_OUTPUT_DIR=./outputs
VIDRAFT_CACHE_ENABLED=true
VIDRAFT_LOG_LEVEL=INFO
```

### 查看配置

```bash
# 列出所有配置
vidraft config list

# 当前配置包括:
# - 百炼平台配置 (LLM模型、视频模型)
# - 视频配置 (9:16, 60秒)
# - 抖音配置 (输出规格、镜头规则)
# - 输出配置
# - 缓存配置
```

## 生成工作流

### 完整流程

ViDraft 目前支持三步生成流程：

```
概念输入 → 文案生成 → 分镜头设计 → [待开发: 视频生成]
```

### 步骤1: 文案生成

从学科概念生成抖音风格文案：

```bash
# 基础用法
vidraft script "认知失调理论"

# 完整参数
vidraft script "认知失调理论" \
  --duration 60 \
  --audience "大学生" \
  --style "douyin_viral" \
  --output outputs/scripts/cognitive_dissonance.json

# 15秒极速版
vidraft script "锚定效应" --duration 15

# 禁用缓存（强制重新生成）
vidraft script "社会认同原理" --no-cache
```

**输出文件结构**:

```json
{
  "concept": "认知失调理论",
  "analysis": {
    "concepts": [...],
    "narrative_structure": {...},
    "visual_style": {...},
    "douyin_optimization": {...}
  },
  "script": {
    "script_id": "script_20250225123456",
    "title": "为什么你死活不肯认错？认知失调揭秘！",
    "total_duration": 60.0,
    "word_count": 180,
    "sections": [
      {
        "section_id": "s1",
        "type": "hook",
        "content": "你有没有发现，人越聪明，越难认错？",
        "duration": 3.0,
        "visual_cue": "人物困惑表情特写",
        "subtitle_style": "large_bold"
      },
      // ... 更多段落
    ],
    "full_text": "完整文案...",
    "douyin_metadata": {
      "suggested_title": "为什么你死活不肯认错？",
      "description": "3分钟看懂认知失调...",
      "hashtags": ["#心理学", "#认知科学", "#自我提升"],
      "cover_text": "认知失调\n你的大脑在撒谎"
    }
  }
}
```

### 步骤2: 分镜头设计

从文案生成分镜头脚本：

```bash
# 基础用法
vidraft storyboard outputs/scripts/cognitive_dissonance.json

# 指定画面比例（默认9:16）
vidraft storyboard script.json --aspect-ratio 9:16

# 自定义输出路径
vidraft storyboard script.json \
  --output outputs/storyboards/cognitive_dissonance_sb.json

# 禁用缓存
vidraft storyboard script.json --no-cache
```

**输出文件结构**:

```json
{
  "storyboard_id": "storyboard_20250225123456",
  "script_id": "script_20250225123456",
  "total_shots": 18,
  "aspect_ratio": "9:16",
  "shots": [
    {
      "shot_id": "shot_001",
      "sequence": 1,
      "visual_prompt": "竖屏构图，人物特写，高对比度，抖音风格，快速剪辑...",
      "audio_text": "你有没有发现，人越聪明，越难认错？",
      "duration": 3.0,
      "shot_type": "close_up",
      "camera": "eye_level",
      "transition": {
        "type": "cut",
        "duration": 0.2
      },
      "style_tags": ["抖音风", "高饱和度", "快节奏"],
      "subtitle": {
        "text": "人越聪明，越难认错？",
        "style": "large_bold",
        "animation": "pop_in"
      }
    },
    // ... 更多镜头
  ],
  "total_duration": 60.0,
  "metadata": {
    "aspect_ratio": "9:16",
    "resolution": "720P",
    "fps": 30,
    "shot_pacing": "fast",
    "average_shot_duration": 3.33
  }
}
```

### 步骤3: 视频生成 (开发中)

```bash
# 此功能正在开发中
vidraft render storyboard.json --output video.mp4
```

## 命令参考

### vidraft script

生成抖音风格文案。

**语法**:
```bash
vidraft script CONCEPT [OPTIONS]
```

**参数**:
- `CONCEPT`: 学科概念（必填）

**选项**:
- `-d, --duration INTEGER`: 视频时长(秒) [15, 30, 60]，默认60
- `-a, --audience TEXT`: 目标受众，默认"大学生"
- `-s, --style TEXT`: 风格 [douyin_viral, educational, animation]
- `-o, --output PATH`: 输出文件路径
- `--no-cache`: 禁用缓存

**示例**:
```bash
vidraft script "认知失调理论" --duration 60 --output script.json
```

### vidraft storyboard

从文案生成分镜头脚本。

**语法**:
```bash
vidraft storyboard SCRIPT_JSON [OPTIONS]
```

**参数**:
- `SCRIPT_JSON`: 文案JSON文件路径（必填）

**选项**:
- `-a, --aspect-ratio TEXT`: 画面比例，默认"9:16"
- `-o, --output PATH`: 输出文件路径
- `--no-cache`: 禁用缓存

**示例**:
```bash
vidraft storyboard script.json --output storyboard.json
```

### vidraft config

配置管理。

**子命令**:
- `list`: 列出所有配置
- `set KEY VALUE`: 设置配置项（开发中）

**示例**:
```bash
vidraft config list
```

### vidraft cache

缓存管理。

**子命令**:
- `stats`: 查看缓存统计
- `clear --confirm`: 清除缓存

**示例**:
```bash
vidraft cache stats
vidraft cache clear --confirm
```

## 使用技巧

### 1. 文案优化

**选择合适的时长**:
- **15秒**: 极速版，只讲一个核心点，适合测试
- **30秒**: 精简版，包含开场+核心+总结
- **60秒**: 完整版，深入讲解，包含案例分析

**选择目标受众**:
- "大学生" - 理论基础较好
- "职场新人" - 实用导向
- "普通大众" - 通俗易懂

### 2. 风格选择

**douyin_viral**: 爆款科普
- 快节奏，高对比度
- 适合吸引眼球

**educational**: 知识干货
- 专业讲解
- 适合深度内容

**animation**: 趣味动画
- 轻松活泼
- 适合年轻受众

### 3. 缓存管理

**查看缓存统计**:
```bash
vidraft cache stats
```

**清除缓存**:
```bash
vidraft cache clear --confirm
```

**禁用缓存**（强制重新生成）:
```bash
vidraft script "概念" --no-cache
vidraft storyboard script.json --no-cache
```

### 4. 批量处理

创建批量处理脚本：

```bash
#!/bin/bash
# batch_generate.sh

concepts=("认知失调理论" "锚定效应" "社会认同原理")

for concept in "${concepts[@]}"; do
  echo "Processing: $concept"

  # 生成文案
  vidraft script "$concept" --duration 60 --output "scripts/${concept}.json"

  # 生成分镜头
  vidraft storyboard "scripts/${concept}.json" --output "storyboards/${concept}_sb.json"

  echo "Completed: $concept"
done
```

## 输出文件说明

### 文案JSON

**文件位置**: `./outputs/scripts/` 或自定义路径

**关键内容**:
- `analysis`: 需求分析结果
- `script.sections`: 6段式文案结构
- `script.douyin_metadata`: 抖音元数据（标题、标签、封面）

### 分镜头JSON

**文件位置**: `./outputs/storyboards/` 或自定义路径

**关键内容**:
- `shots`: 镜头列表（15-20个）
- `shots[].visual_prompt`: 画面描述（用于视频生成）
- `shots[].audio_text`: 配音文案
- `shots[].duration`: 镜头时长
- `shots[].transition`: 转场效果

## 常见问题

### Q: API调用失败怎么办？

A: 检查以下几点：
1. API密钥是否正确配置在 `.env` 文件中
2. 网络连接是否正常
3. API配额是否用完
4. 查看日志: `vidraft script "测试" -v`

### Q: 生成的文案质量不佳？

A: 尝试以下方法：
1. 更具体地描述概念
2. 调整目标受众参数
3. 尝试不同的风格选项
4. 使用 `--no-cache` 重新生成

### Q: 如何提高生成速度？

A:
1. 启用缓存（默认启用）
2. 使用较短的时长（15秒或30秒）
3. 避免频繁重新生成相同内容

### Q: 可以生成长视频吗？

A: 当前仅支持抖音标准的15/30/60秒时长。长视频支持计划在未来版本中实现。

### Q: 支持其他语言吗？

A: 当前仅支持中文内容。多语言支持计划在未来版本中实现。

### Q: 如何查看详细日志？

A:
```bash
# 详细输出
vidraft script "概念" -v

# 查看日志文件
cat ./vidraft.log
```

## 下一步

- 查看 [DESIGN.md](DESIGN.md) 了解详细设计
- 查看 [PROGRESS.md](PROGRESS.md) 了解开发进度
- 查看 [PHASE3_COMPLETE.md](PHASE3_COMPLETE.md) 了解最新实现

---

**文档版本**: v0.3.0
**最后更新**: 2025-02-25
**项目版本**: v0.1.0
