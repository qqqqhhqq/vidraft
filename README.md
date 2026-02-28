# ViDraft - AI视频生成工作流工具

> 抖音教育视频自动化生产工具 - 从概念到视频的一站式解决方案

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-0.2.0-orange)](pyproject.toml)

## 项目简介

ViDraft 是一个基于**火山方舟**和**阿里百炼**平台的AI视频生成CLI工具，专注于**抖音平台教育类视频**的自动化生产。它能够将心理学、认知科学、社会学、经济学等学科概念自动转化为符合抖音平台规范的爆款短视频。

**✨ 最新更新**: 现已支持火山方舟API，提供更强大的视频和图像生成能力！

### 核心特性

- **🎯 抖音原生优化**: 完全适配抖音9:16竖屏规格，60秒标准时长
- **⚡ 爆款文案生成**: 自动生成符合"黄金3秒法则"的抖音风格文案
- **🎬 智能分镜头设计**: 快节奏剪辑（2-3秒/镜头），自动生成画面描述
- **🔄 端到端自动化**: 从概念分析到视频生成的完整工作流
- **💾 智能缓存**: 避免重复生成，节省API成本
- **🎨 多种风格**: 支持爆款科普、知识干货、趣味动画等多种风格

## 快速开始

### 环境要求

- Python 3.10+
- ffmpeg (用于视频处理)
- 火山方舟API密钥（推荐）或阿里百炼API密钥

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
# 方式1: 使用火山方舟（推荐）
export ARK_API_KEY="your_volcengine_api_key"
export API_PROVIDER="volcengine"

# 方式2: 使用阿里百炼
export BAILIAN_API_KEY="your_bailian_api_key"
export API_PROVIDER="bailian"

# 验证安装
vidraft --version
```

## 🎬 如何使用生成视频

### 方式1: 一键生成（推荐）

```bash
# 最简单 - 使用默认配置生成60秒抖音视频
vidraft generate "认知失调理论"

# 指定时长
vidraft generate "社会认同原理" --duration 30

# 指定输出路径
vidraft generate "锚定效应" --output my_video.mp4
```

**生成的视频包含**：
- 📹 9:16竖屏视频（1080×1920, 30fps）
- 📝 爆款文案（黄金3秒开场、6段式结构）
- 🎬 快节奏剪辑（20个镜头，每个2-5秒）
- 🎨 抖音风格字幕（大字体、关键词高亮）
- 🏷️ 话题标签建议
- 📊 元数据文件（标题、描述、封面文字）

### 方式2: 交互式模式（新手友好）

```bash
vidraft interactive
```

系统会引导你完成：

```
? 请输入学科概念：认知失调理论
? 视频时长：
  ❯ 60秒 (标准版，适合完整讲解)
    30秒 (精简版，适合快节奏)
    15秒 (极限版，只讲一个点)
? 目标受众：大学生
? 抖音风格：
  ❯ 爆款科普 (快节奏+高对比度)

✓ 需求分析完成
✓ 文案生成完成 (180字)
✓ 分镜头设计完成 (20个镜头)
⠧ 生成视频片段 [8/20]

🎉 抖音视频已就绪！
📹 输出: douyin_output.mp4
📝 标题: 为什么你死活不肯认错？
🏷️  话题: #心理学 #认知科学 #自我提升
```

### 方式3: 分步生成（高级控制）

#### 步骤1: 生成文案

```bash
vidraft script "认知失调理论" \
  --duration 60 \
  --audience 大学生 \
  --output script.json

# 查看生成的文案
cat script.json | jq '.script.title'
# 输出: "为什么你死活不肯认错？认知失调揭秘！"

cat script.json | jq '.script.douyin_metadata'
# 输出话题标签和封面建议
```

#### 步骤2: 生成分镜头

```bash
vidraft storyboard script.json --output storyboard.json

# 查看镜头数量
cat storyboard.json | jq '.total_shots'
# 输出: 20
```

#### 步骤3: 生成视频

```bash
vidraft render storyboard.json --output video.mp4
```

## 📱 抖音发布流程

生成视频后：

```bash
# 1. 验证视频质量
vidraft validate video.mp4

# 2. 获取元数据
cat video_metadata.json
# 包含: 标题、描述、话题标签、封面文字

# 3. 上传到抖音APP
# - 打开抖音 → 点击"+" → 上传video.mp4
# - 输入标题（从metadata获取）
# - 添加话题标签（从metadata获取）
# - 发布
```

## 🎯 使用示例

### 基础用法

```bash
# 查看帮助
vidraft --help

# 1. 生成文案
vidraft script "认知失调理论" --duration 60 --output script.json

# 2. 生成分镜头
vidraft storyboard script.json --output storyboard.json

# 查看配置
vidraft config list

# 查看缓存统计
vidraft cache stats
```

## 开发进度

### ✅ 已完成

#### Phase 1: 项目基础搭建 (100%)
- [x] 项目结构初始化
- [x] 配置管理系统
- [x] CLI框架搭建
- [x] 日志系统
- [x] 抖音默认配置

#### Phase 2: 需求分析与文案生成 (100%)
- [x] 需求分析器 (DemandAnalyzer)
- [x] 文案生成器 (ScriptWriter)
- [x] 抖音提示词模板
- [x] LLM集成与重试机制
- [x] 缓存系统

#### Phase 3: 分镜头设计 (100%)
- [x] 分镜头设计器 (StoryboardDesigner)
- [x] 抖音快节奏拆分算法 (2-5秒/镜头)
- [x] 9:16竖屏画面描述生成
- [x] 转场效果配置
- [x] CLI集成 (vidraft storyboard命令)

#### Phase 4: 视频与音频生成 (100%)
- [x] 万相2.6 i2v API集成
- [x] TTS音频生成
- [x] 异步任务管理
- [x] 并发控制 (5个并发)
- [x] 重试机制
- [x] 缓存支持
- [x] 批量生成

#### Phase 5: 视频组装与后处理 (95%)
- [x] FFmpeg视频组装
- [x] 抖音风格字幕生成
- [x] 快速转场效果
- [x] 音视频同步
- [x] 字幕烧录
- [x] 视频优化
- [ ] 中文字体支持（待系统配置）

### 🚧 待开发

#### Phase 6: 工作流编排 (0%)
- [ ] 端到端流程编排
- [ ] 状态机管理
- [ ] 进度监控
- [ ] 错误恢复

#### Phase 7: 抖音专项功能 (0%)
- [ ] 话题标签生成器
- [ ] 封面文字生成
- [ ] 标题优化建议
- [ ] 热点话题分析

## 项目结构

```
vidraft/
├── src/
│   ├── __init__.py
│   ├── main.py                 # CLI入口
│   ├── config/                 # 配置管理
│   │   ├── __init__.py
│   │   └── settings.py         # 配置管理器
│   ├── core/                   # 核心模块
│   │   ├── __init__.py
│   │   ├── analyzer.py         # 需求分析器 ✅
│   │   ├── script_writer.py    # 文案生成器 ✅
│   │   ├── storyboard.py       # 分镜头设计器 ✅
│   │   └── orchestrator.py     # 工作流编排器 🚧
│   ├── generators/             # 生成器
│   │   ├── __init__.py
│   │   ├── base_client.py      # API基类 ✅
│   │   ├── video_client.py     # 视频生成客户端 ✅
│   │   └── audio_client.py     # 音频生成客户端 ✅
│   ├── processors/             # 处理器
│   │   ├── __init__.py
│   │   ├── video_assembler.py  # 视频组装器 ✅
│   │   ├── subtitle_generator.py # 字幕生成器 ✅
│   │   └── cache_manager.py    # 缓存管理器 🚧
│   ├── commands/               # CLI命令 (集成在main.py)
│   │   ├── __init__.py
│   │   ├── generate_cmd.py     # generate命令 🚧
│   │   ├── script_cmd.py       # script命令 ✅
│   │   ├── storyboard_cmd.py   # storyboard命令 ✅
│   │   └── douyin_cmd.py       # douyin命令 🚧
│   ├── utils/                  # 工具函数
│   │   ├── __init__.py
│   │   ├── hashtag_generator.py 🚧
│   │   ├── title_optimizer.py  🚧
│   │   └── douyin_helper.py    🚧
│   └── models/                 # 数据模型
│       ├── __init__.py
│       ├── script.py           # 文案模型 ✅
│       ├── storyboard.py       # 分镜头模型 🚧
│       └── video_config.py     # 视频配置模型 ✅
├── tests/                      # 测试
│   ├── test_analyzer.py        # 分析器测试 ✅
│   ├── test_script_writer.py   # 文案生成器测试 ✅
│   ├── test_storyboard.py      # 分镜头测试 ✅
│   ├── test_video_client.py    # 视频客户端测试 ✅
│   ├── test_audio_client.py    # 音频客户端测试 ✅
│   ├── test_subtitle_generator.py # 字幕生成器测试 ✅
│   └── test_video_assembler.py # 视频组装器测试 ✅
├── prompts/                    # 提示词模板
│   ├── analyze.txt             # 需求分析提示词 ✅
│   ├── script_douyin.txt       # 抖音文案提示词 ✅
│   └── storyboard_douyin.txt   # 抖音分镜提示词 ✅
├── outputs/                    # 输出目录
│   ├── videos/                 # 最终视频
│   ├── clips/                  # 视频片段
│   └── metadata/               # 元数据JSON
├── docs/                       # 文档
│   └── DESIGN.md               # 详细设计文档
├── config.yaml                 # 配置文件（抖音默认）
├── pyproject.toml              # 项目配置
├── .env.example                # 环境变量示例
└── README.md                   # 项目说明
```

## 技术栈

- **Python 3.10+**: 主要开发语言
- **Click**: CLI框架
- **Pydantic**: 数据验证
- **火山方舟/阿里百炼**: AI生成API
- **FFmpeg**: 视频处理
- **Rich**: 终端美化
- **Pytest**: 测试框架

## 开发指南

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_analyzer.py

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

1. 在对应模块创建功能函数
2. 编写单元测试
3. 更新CLI命令（如需要）
4. 更新文档
5. 运行测试确保通过

## 配置说明

### 抖音默认配置

```yaml
video:
  aspect_ratio: "9:16"  # 竖屏
  resolution: "720P"    # 可选 720P/1080P
  fps: 30
  style: "douyin_viral"
  default_duration: 60  # 秒

douyin:
  shot_rules:
    min_duration: 2     # 最短2秒
    max_duration: 5     # 最长5秒
    optimal_duration: 3 # 最佳3秒
    transition_time: 0.3 # 转场时间
```

## 使用示例

### 生成文案

```bash
# 基础用法
vidraft script "认知失调理论"

# 指定参数
vidraft script "社会认同原理" \
  --duration 60 \
  --audience "大学生" \
  --style "douyin_viral" \
  --output my_script.json

# 禁用缓存
vidraft script "锚定效应" --no-cache
```

### 查看结果

```bash
# 生成的JSON文件包含:
# - analysis: 需求分析结果
# - script: 完整文案
#   - sections: 6段式结构文案
#   - douyin_metadata: 抖音元数据（标题、标签、封面）

cat my_script.json | jq '.script.douyin_metadata'
```

## 常见问题

### Q: 如何获取火山方舟API密钥？

A: 访问 [火山方舟平台](https://console.volcengine.com/ark) 注册并创建API密钥。推荐使用火山方舟，支持更长的视频时长（2-12秒）和音画同步生成。

### Q: 如何获取百炼API密钥？

A: 访问 [阿里百炼平台](https://bailian.console.aliyun.com/) 注册并创建API密钥。

### Q: 支持哪些视频时长？

A:
- 火山方舟：2-12秒（推荐）
- 阿里百炼：2-5秒

### Q: 如何切换API提供商？

A: 修改 `config.yaml` 中的 `api_provider` 字段：
```yaml
api_provider: "volcengine"  # 或 "bailian"
```

或设置环境变量：
```bash
export API_PROVIDER=volcengine
```

### Q: 可以生成其他平台的视频吗？

A: 当前专注于抖音平台，未来计划支持快手、视频号等平台。

### Q: 缓存如何工作？

A: 基于内容hash的缓存系统，相同输入直接返回缓存结果，节省API成本。注意：切换API提供商后，缓存会失效。

## 贡献指南

欢迎贡献！请遵循以下流程：

1. Fork本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

### 开发规范

- 遵循PEP 8代码规范
- 编写单元测试（覆盖率>80%）
- 更新相关文档
- 使用类型提示

## 路线图

### v0.2.0 (进行中)
- [ ] 完成分镜头设计模块
- [ ] 集成万相2.6 i2v API
- [ ] 实现视频组装功能

### v0.3.0 (计划中)
- [ ] 端到端视频生成
- [ ] 抖音专项功能
- [ ] Web界面

### v1.0.0 (未来)
- [ ] 多平台支持
- [ ] 批量生成模式
- [ ] 本地模型支持

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 联系方式

- 项目主页: [https://github.com/yourname/vidraft](https://github.com/yourname/vidraft)
- 问题反馈: [GitHub Issues](https://github.com/yourname/vidraft/issues)

## 致谢

- [火山方舟](https://console.volcengine.com/ark) - 提供强大的视频生成API
- [阿里百炼平台](https://bailian.console.aliyun.com/) - 提供LLM和视频生成API
- [Click](https://click.palletsprojects.com/) - 优秀的CLI框架
- [Rich](https://rich.readthedocs.io/) - 美化终端输出

---

⭐ 如果这个项目对你有帮助，请给个Star！
