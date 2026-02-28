# 🎬 ViDraft

<div align="center">

**AI-Powered Douyin Video Generation Workflow**

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Code style](https://img.shields.io/badge/code%20style-black.svg)](https://github.com/psf/black)

**从概念到视频的一站式AI自动化解决方案**

[功能特性](#-核心特性) • [快速开始](#-快速开始) • [使用文档](#-使用指南) • [架构设计](#%EF%B8%8F-项目架构) • [贡献指南](#-贡献指南)

</div>

---

## 📖 项目简介

**ViDraft** 是一个基于**火山方舟 Seedance API** 和 **阿里百炼 Wanxiang API** 的AI视频自动化生成工具，专注于**抖音教育类短视频**的智能化生产。

> 💡 **核心理念**：输入一个学科概念（如"认知失调"、"锚定效应"），自动生成符合抖音爆款规范的竖屏短视频。

### ✨ 为什么选择 ViDraft？

- 🎯 **开箱即用** - 一行命令从概念生成视频
- 🚀 **质量保证** - 内置质量评估器，确保生成质量
- 💰 **成本优化** - 智能缓存机制，避免重复生成
- 🎨 **抖音原生** - 完全适配抖音9:16竖屏、快节奏、爆款风格
- 🔄 **端到端** - 概念分析 → 文案生成 → 分镜设计 → 视频生成 → 组装输出

---

## 🎯 核心特性

### 🤖 AI驱动的内容生成
- **智能需求分析** - 自动提取知识点和传播策略
- **爆款文案生成** - 符合"黄金3秒法则"的抖音风格文案
- **智能分镜头设计** - 自动生成9:16竖屏画面描述
- **质量评估系统** - 6维度质量评分（86.39分评估系统）

### 🎬 专业视频生成
- **火山方舟 Seedance API** - 支持2-5秒视频生成，音画同步
- **阿里百炼 Wanxiang API** - 备用视频生成方案
- **批量并发生成** - 最多5个并发任务，提升效率
- **智能重试机制** - API调用失败自动重试

### 📊 抖音原生适配
- **9:16竖屏规格** - 完美适配抖音
- **快节奏剪辑** - 2-5秒/镜头，平均20个镜头/视频
- **动态字幕** - 大字体、关键词高亮、动画效果
- **元数据生成** - 标题、描述、话题标签自动生成

### ⚡ 性能与成本优化
- **智能缓存系统** - 基于内容hash的缓存，避免重复API调用
- **异步任务管理** - 异步并发处理，提升生成速度
- **进度可视化** - Rich终端UI，实时显示生成进度

---

## 🚀 快速开始

### 环境要求

- **Python** 3.10+
- **FFmpeg** - 用于视频处理和字幕烧录
- **API密钥** - 火山方舟（推荐）或阿里百炼

### 📦 安装

```bash
# 1. 克隆仓库
git clone https://github.com/yourname/vidraft.git
cd vidraft

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 3. 安装依赖
pip install -e .

# 4. 配置API密钥
cp .env.example .env
# 编辑 .env 文件，填入您的API密钥
```

### 🔑 配置API密钥

**方式1: 火山方舟（推荐）**

```bash
export ARK_API_KEY="your_volcengine_api_key"
export API_PROVIDER="volcengine"
```

**方式2: 阿里百炼**

```bash
export BAILIAN_API_KEY="your_bailian_api_key"
export API_PROVIDER="bailian"
```

### 🎬 生成您的第一个视频

```bash
# 最简单 - 一键生成60秒抖音视频
python -m src.main generate "水桶定律" -a "大众"

# 指定时长
python -m src.main generate "认知失调" --duration 30

# 完整参数
python -m src.main generate "锚定效应" \
  --audience "大学生" \
  --duration 60 \
  --style douyin_viral \
  --output my_video.mp4
```

**输出示例：**
```
╭───────────────────── 🎉 完成 ──────────────────────╮
│ ✅ 抖音视频生成完成！                              │
│                                                    │
│ 📹 规格: 1080x1920 (30.0)fps                       │
│ ⏱️  时长: 86.3秒                                    │
│ 🎬 镜头: 17个                                      │
│ 💾 输出: outputs/videos/douyin_20260228_113037.mp4  │
╰────────────────────────────────────────────────────╯
```

---

## 📖 使用指南

### 命令行界面

```bash
# 查看帮助
python -m src.main --help

# 查看版本
python -m src.main --version

# 生成视频（核心命令）
python -m src.main generate [CONCEPT] [OPTIONS]
```

### 核心命令

#### 1️⃣ 生成视频（端到端）

```bash
python -m src.main generate "概念名称" \
  --audience "目标受众" \
  --duration 60 \
  --style douyin_viral
```

**参数说明：**
- `CONCEPT` - 学科概念（必填）
- `-a, --audience` - 目标受众（如：大学生、职场人士）
- `-d, --duration` - 视频时长：15/30/60秒
- `-s, --style` - 视频风格：douyin_viral/educational/animation
- `-o, --output` - 输出文件路径
- `--no-cache` - 禁用缓存

#### 2️⃣ 仅生成文案

```bash
python -m src.main script "概念名称" \
  --duration 60 \
  --audience "大学生"
```

#### 3️⃣ 从文案生成分镜

```bash
python -m src.main storyboard script.json
```

#### 4️⃣ 缓存管理

```bash
# 查看缓存统计
python -m src.main cache stats

# 清理缓存
python -m src.main cache clear
```

### 📊 输出文件结构

```
outputs/
├── videos/                     # 最终视频
│   └── douyin_20260228_113037.mp4
├── clips/                      # 视频片段
│   ├── clip_000.mp4
│   ├── clip_001.mp4
│   └── ...
├── metadata/                   # 元数据
│   ├── req_xxx_script.json
│   ├── req_xxx_storyboard.json
│   └── req_xxx_metadata.json
└── cache/                      # 缓存数据
```

---

## ⚙️ 配置说明

### 质量评估配置

```yaml
quality_evaluation:
  enabled: true
  threshold: 85.0              # 总分阈值
  use_llm: true                # 使用LLM评估
  cache_enabled: true
  veto_rules_enabled: true     # 启用一票否决

  # 一票否决规则
  veto_rules:
    visual_coherence: 40.0
    narrative_completeness: 50.0
    generative_risk: 30.0

  # 维度权重
  dimension_weights:
    visual_coherence: 0.25
    transition_smoothness: 0.20
    narrative_completeness: 0.20
    generative_risk: 0.20
    visual_complexity_index: 0.10
    prompt_convertibility: 0.05
```

### 视频生成配置

```yaml
video:
  aspect_ratio: "9:16"         # 抖音竖屏
  resolution: "720P"           # 720P或1080P
  fps: 30
  style: "douyin_viral"
  default_duration: 60
  use_generated_audio: true     # 使用Seedance内置音频

douyin:
  output_specs:
    resolution: "1080x1920"
    codec: "libx264"
    preset: "medium"
    crf: 23
    audio_codec: "aac"

  # 字幕样式
  subtitle_styles:
    large_bold:
      font: "思源黑体 Bold"
      size: 80
      color: "white"
```

---

## 🏗️ 项目架构

```
vidraft/
├── src/
│   ├── core/                      # 核心模块
│   │   ├── analyzer.py           # 需求分析器
│   │   ├── script_writer.py      # 文案生成器
│   │   ├── storyboard.py         # 分镜头设计器
│   │   ├── quality_evaluator.py  # 质量评估器 ⭐
│   │   └── orchestrator.py       # 工作流编排器
│   ├── generators/                # API客户端
│   │   ├── video_client.py       # 视频生成（Seedance）
│   │   ├── image_client.py       # 图像生成
│   │   ├── audio_client.py       # 音频生成
│   │   └── llm_client.py         # LLM客户端
│   ├── processors/                # 视频处理
│   │   ├── video_assembler.py    # 视频组装
│   │   └── subtitle_generator.py # 字幕生成
│   ├── models/                    # 数据模型
│   │   └── quality.py            # 质量评估模型
│   └── main.py                   # CLI入口
├── tests/                         # 测试套件
├── prompts/                       # 提示词模板
├── config.yaml                    # 配置文件
└── pyproject.toml                 # 项目配置
```

### 🔄 核心工作流

```
1️⃣ 需求分析 (DemandAnalyzer)
   └─> 提取知识点、传播策略、目标受众

2️⃣ 文案生成 (ScriptWriter)
   └─> 6段式抖音爆款文案（黄金3秒+痛点+概念+案例+总结+CTA）

3️⃣ 分镜头设计 (StoryboardDesigner)
   └─> 17个镜头（3秒/镜头），9:16竖屏画面描述

4️⃣ 质量评估 (QualityEvaluator) ⭐
   └─> 6维度评分，阈值85分，自动重试机制

5️⃣ 视频生成 (VideoClient)
   └─> Seedance API批量生成视频片段

6️⃣ 视频组装 (VideoAssembler)
   └─> FFmpeg拼接、字幕烧录、格式转换
```

---

## 🎯 质量评估系统

### 评估维度

| 维度 | 权重 | 说明 |
|------|------|------|
| **visual_coherence** | 25% | 场景连贯性、主体一致性 |
| **transition_smoothness** | 20% | 段落逻辑承接、转场流畅度 |
| **narrative_completeness** | 20% | 问题→原因→机制→解决→总结 |
| **generative_risk** | 20% | 抽象概念具象化、信息过载检测 |
| **visual_complexity_index** | 10% | 视觉元素数量统计 |
| **prompt_convertibility** | 5% | Prompt可转换性评级 |

### 评分机制

- **总分计算**：加权平均（0-100分）
- **通过阈值**：85分
- **一票否决**：任一维度低于阈值直接拦截
- **自动重试**：未通过自动改进建议并重试（最多2次）

---

## 📝 开发指南

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_quality_evaluator.py

# 查看覆盖率
pytest --cov=src tests/
```

### 代码规范

```bash
# 代码格式化
black src/ tests/

# 类型检查
mypy src/

# 代码检查
ruff check src/ tests/
```

### 添加新功能

1. 创建功能分支
2. 编写代码和测试
3. 运行测试确保通过
4. 更新文档
5. 提交Pull Request

---

## 🔧 常见问题

### Q: 视频生成时间？

A: 60秒视频约需40-50分钟（17个片段 × ~2分钟/片段）

### Q: 如何提升生成速度？

A:
- 启用缓存（默认开启）
- 使用更短的时长（30秒 vs 60秒）
- 确保网络稳定

### Q: 中文乱码问题？

A: 已修复（v0.3.0+）。使用 `ensure_ascii=False` 确保中文正确传输。

### Q: 质量评估失败怎么办？

A: 系统会自动重试（最多2次），并根据评估报告改进storyboard。

---

## 🗺️ 路线图

### ✅ v0.3.0 (已完成)
- [x] 质量评估系统
- [x] 中文乱码修复
- [x] 自动重试机制
- [x] 端到端工作流

### 🚧 v0.4.0 (计划中)
- [ ] Web界面
- [ ] 批量生成模式
- [ ] 更多视频风格
- [ ] 本地模型支持

### 💡 v1.0.0 (未来)
- [ ] 多平台支持（快手、视频号）
- [ ] 实时预览功能
- [ ] AI剪辑助手
- [ ] 云端部署版本

---

## 🤝 贡献指南

欢迎各种形式的贡献！

### 贡献方式

- 🐛 **报告Bug** - 提Issue详细描述问题
- 💡 **提出建议** - 新功能想法、优化建议
- 🔧 **提交代码** - Fork → 修改 → PR
- 📖 **改进文档** - 完善使用文档、示例

### 开发流程

1. Fork本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

### 代码规范

- 遵循 [PEP 8](https://pep8.org/)
- 编写单元测试（覆盖率>80%）
- 添加类型提示
- 更新相关文档

---

## 📄 许可证

本项目采用 [MIT](LICENSE) 许可证。

---

## 🙏 致谢

感谢以下开源项目和服务：

- [火山方舟 Seedance API](https://console.volcengine.com/ark) - 强大的视频生成API
- [阿里百炼 Wanxiang API](https://bailian.console.aliyun.com/) - LLM和视频生成API
- [Click](https://click.palletsprojects.com/) - 优雅的CLI框架
- [Rich](https://rich.readthedocs.io/) - 终端美化
- [Pydantic](https://docs.pydantic.dev/) - 数据验证
- [FFmpeg](https://ffmpeg.org/) - 视频处理

---

<div align="center">

**⭐ 如果这个项目对您有帮助，请给个Star！**

**Made with ❤️ by [qiuhao](https://github.com/qiuhao)**

</div>
