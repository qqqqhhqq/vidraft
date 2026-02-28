# ViDraft 项目总结

## 项目概述

**ViDraft** 是一个基于阿里百炼平台的AI视频生成工作流工具，专注于抖音平台教育类视频的自动化生产。

**项目状态**: ✅ Phase 1-3 完成 (42%)
**当前版本**: v0.1.0
**开发周期**: 2025-02-25
**代码行数**: ~2,031行 (Python)

## 完成的功能

### ✅ Phase 1: 项目基础搭建 (100%)

**完成时间**: 2025-02-25

**关键成果**:
- 完整的项目目录结构
- Pydantic配置管理系统
- Click CLI框架
- Rich终端美化
- 抖音默认配置 (9:16, 60s, 30fps)

**文件清单**:
- `pyproject.toml` - 项目配置
- `config.yaml` - 抖音优化配置
- `.env.example` - 环境变量模板
- `src/config/settings.py` - 配置管理器 (168行)
- `src/main.py` - CLI入口 (450+行)
- `src/models/__init__.py` - 数据模型

### ✅ Phase 2: 需求分析与文案生成 (100%)

**完成时间**: 2025-02-25

**关键成果**:
- 需求分析器 - LLM驱动的概念分析
- 文案生成器 - 抖音6段式爆款文案
- 提示词工程 - 抖音专用Prompt
- 缓存机制 - 避免重复生成
- 重试机制 - 指数退避策略

**文件清单**:
- `src/core/analyzer.py` - 需求分析器 (237行)
- `src/core/script_writer.py` - 文案生成器 (291行)
- `prompts/analyze.txt` - 分析提示词
- `prompts/script_douyin.txt` - 文案提示词
- `tests/test_analyzer.py` - 测试 (5个用例)
- `tests/test_script_writer.py` - 测试 (5个用例)

**功能特性**:
- 概念拆解与关键点提取
- 抖音话题热度分析
- 黄金3秒开场生成
- 字数自动控制 (15/30/60秒)
- 抖音元数据生成 (标题、标签、封面)

### ✅ Phase 3: 分镜头设计 (100%)

**完成时间**: 2025-02-25

**关键成果**:
- 分镜头设计器 - 智能拆分算法
- 快节奏剪辑 - 2-5秒/镜头
- 9:16竖屏构图 - 抖音标准
- 多种镜头类型 - 特写/中景/图形动画
- 转场效果库 - cut/fade/slide/zoom
- CLI集成 - storyboard命令

**文件清单**:
- `src/core/storyboard.py` - 分镜头设计器 (447行)
- `prompts/storyboard_douyin.txt` - 分镜提示词
- `tests/test_storyboard.py` - 测试 (11个用例)
- `src/main.py` - 添加storyboard命令

**功能特性**:
- LLM驱动的智能拆分
- 镜头数量自动计算 (60秒→15-20个镜头)
- 画面描述生成 (竖屏构图+抖音风格)
- 镜头类型智能选择
- 字幕样式映射
- 简化版本 (无LLM时)

## 技术架构

### 核心技术栈

| 组件 | 技术 | 用途 |
|------|------|------|
| CLI框架 | Click 8.1+ | 命令行界面 |
| 数据验证 | Pydantic 2.0+ | 配置和模型验证 |
| LLM集成 | DashScope 1.14+ | 阿里百炼API |
| 终端美化 | Rich 13.7+ | CLI输出美化 |
| 配置管理 | PyYAML 6.0+ | YAML配置文件 |
| 重试机制 | Tenacity 8.2+ | 指数退避重试 |
| 异步支持 | Aiohttp 3.9+ | 异步HTTP请求 |
| 测试框架 | Pytest 7.4+ | 单元测试 |

### 数据流

```
用户输入概念
    ↓
需求分析器 (LLM)
    ↓
文案生成器 (LLM)
    ↓
分镜头设计器 (LLM)
    ↓
[Phase 4] 视频生成 (API)
    ↓
[Phase 5] 视频组装 (FFmpeg)
    ↓
最终视频输出
```

### 缓存架构

```
┌─────────────────────────────────┐
│         内容 Hash               │
│  (concept + duration + style)   │
└────────────┬────────────────────┘
             │
             ↓
┌─────────────────────────────────┐
│         MD5 哈希                 │
│    (32位十六进制字符串)          │
└────────────┬────────────────────┘
             │
             ↓
┌─────────────────────────────────┐
│      缓存文件系统                │
│  ./cache/{type}/{hash}.json     │
│                                 │
│  - analysis/    需求分析缓存     │
│  - scripts/     文案缓存         │
│  - storyboards/ 分镜头缓存       │
└─────────────────────────────────┘
```

## 测试覆盖

### 测试统计

| 模块 | 测试文件 | 测试用例 | 通过率 |
|------|----------|----------|--------|
| analyzer | test_analyzer.py | 5 | 100% |
| script_writer | test_script_writer.py | 5 | 100% |
| storyboard | test_storyboard.py | 11 | 100% |
| **总计** | **3个文件** | **21个用例** | **100%** |

### 测试类型

- ✅ 单元测试 - 核心模块功能
- ✅ 集成测试 - 多模块协作
- ✅ 边界测试 - 异常输入处理
- ✅ Mock测试 - LLM响应模拟

## 命令行界面

### 可用命令

```bash
# 核心命令
vidraft script CONCEPT          # 生成文案
vidraft storyboard SCRIPT_JSON  # 生成分镜头
vidraft generate CONCEPT        # 端到端生成 (开发中)

# 配置管理
vidraft config list             # 查看配置
vidraft config set KEY VALUE    # 设置配置 (开发中)

# 缓存管理
vidraft cache stats             # 缓存统计
vidraft cache clear --confirm   # 清除缓存

# 抖音功能 (开发中)
vidraft douyin tags CONCEPT     # 生成标签
vidraft douyin cover CONCEPT    # 生成封面
```

### 使用示例

```bash
# 完整工作流
vidraft script "认知失调理论" --duration 60 --output script.json
vidraft storyboard script.json --output storyboard.json

# 查看结果
cat script.json | jq '.script.douyin_metadata'
cat storyboard.json | jq '.total_shots'
```

## 项目统计

### 代码统计

| 指标 | 数值 |
|------|------|
| Python文件 | 17个 |
| 总代码行数 | ~2,031行 |
| 核心模块 | 3个 (analyzer, script_writer, storyboard) |
| 提示词模板 | 3个 |
| 测试文件 | 3个 |
| 测试用例 | 21个 |
| 文档文件 | 5个 |

### 文件分布

```
src/
├── config/       168行  (配置管理)
├── core/         975行  (核心逻辑)
│   ├── analyzer.py      237行
│   ├── script_writer.py 291行
│   └── storyboard.py    447行
├── models/       147行  (数据模型)
└── main.py       450+行 (CLI入口)

tests/            377行  (测试代码)
prompts/          3个    (提示词模板)
docs/             5个    (文档)
```

## 设计模式

### 1. 策略模式

不同段落的镜头类型选择：
```python
def _select_shot_type(section: dict) -> ShotType:
    if section_type == "hook":
        return ShotType.CLOSE_UP
    elif section_type == "concept":
        return ShotType.GRAPHIC
    # ...
```

### 2. 模板方法模式

提示词模板渲染：
```python
template = load_template()
prompt = template.format(
    concept=concept,
    duration=duration,
)
```

### 3. 缓存模式

基于内容Hash的缓存：
```python
cache_key = hashlib.md5(
    f"{concept}_{duration}_{style}".encode()
).hexdigest()
```

### 4. 重试模式

指数退避重试：
```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
)
def _call_llm(prompt: str) -> str:
    # LLM调用
```

## 抖音优化

### 视频规格

| 参数 | 值 |
|------|-----|
| 分辨率 | 1080×1920 (9:16) |
| 时长 | 15/30/60秒 |
| 帧率 | 30fps |
| 编码 | H.264 |
| 格式 | MP4 |

### 文案结构

```
0-3秒:    黄金开场 (hook)
3-10秒:   痛点阐述 (pain_point)
10-40秒:  核心知识 (concept)
40-50秒:  实例演示 (example)
50-57秒:  总结升华 (summary)
57-60秒:  引导互动 (cta)
```

### 分镜头规则

| 规则 | 数值 |
|------|------|
| 最短镜头 | 2秒 |
| 最长镜头 | 5秒 |
| 最佳时长 | 3秒 |
| 转场时间 | 0.2-0.3秒 |
| 镜头数量 | 15-20个 (60秒) |

### 字幕样式

| 样式 | 字号 | 用途 |
|------|------|------|
| large_bold | 80px | 开场、总结 |
| highlight | 90px | 核心概念 (金色) |
| normal | 70px | 普通叙述 |

## 已知限制

### 技术限制

1. **LLM依赖**: 需要稳定的网络连接和API配额
2. **生成成本**: 每次生成需要调用LLM API
3. **质量波动**: LLM生成质量可能不稳定
4. **时长限制**: 当前仅支持15/30/60秒

### 功能限制

1. **单一平台**: 仅支持抖音
2. **单一语言**: 仅支持中文
3. **无视频生成**: Phase 4-7待开发
4. **无批量处理**: 需要手动循环

## 未来计划

### Phase 4: 视频与音频生成 (优先级: 高)

**目标**: 集成万相2.6 i2v和TTS API

**关键任务**:
- [ ] 视频生成客户端
- [ ] 音频生成客户端
- [ ] 异步任务管理
- [ ] 并发控制 (5个并发)

**预估工作量**: 6-8小时

### Phase 5: 视频组装 (优先级: 高)

**目标**: 使用FFmpeg合成抖音视频

**关键任务**:
- [ ] FFmpeg集成
- [ ] 字幕生成
- [ ] 转场效果
- [ ] 音视频同步

**预估工作量**: 4-6小时

### Phase 6: 工作流编排 (优先级: 高)

**目标**: 端到端流程协调

**关键任务**:
- [ ] 状态机实现
- [ ] 进度监控
- [ ] 错误恢复
- [ ] 断点续传

**预估工作量**: 4-5小时

### Phase 7: 抖音专项 (优先级: 中)

**目标**: 完善抖音生态功能

**关键任务**:
- [ ] 话题标签生成器
- [ ] 封面生成器
- [ ] 标题优化
- [ ] 批量生成

**预估工作量**: 3-4小时

## 贡献指南

### 开发环境

```bash
# 克隆项目
git clone https://github.com/yourname/vidraft.git
cd vidraft

# 创建虚拟环境
python -m venv venv
source venv/bin/activate

# 安装依赖
pip install -e ".[dev]"

# 运行测试
pytest tests/ -v

# 代码格式化
black src/ tests/

# 类型检查
mypy src/
```

### 代码规范

- 遵循PEP 8
- 使用类型注解
- 编写单元测试
- 更新文档
- 提交前运行测试

## 文档资源

- [README.md](../README.md) - 项目概述
- [DESIGN.md](DESIGN.md) - 详细设计
- [PROGRESS.md](PROGRESS.md) - 开发进度
- [WORKFLOW.md](WORKFLOW.md) - 使用指南
- [PHASE3_COMPLETE.md](PHASE3_COMPLETE.md) - Phase 3报告

## 许可证

MIT License - 详见 [LICENSE](../LICENSE)

## 致谢

- [阿里百炼平台](https://bailian.console.aliyun.com/) - LLM和视频生成API
- [Click](https://click.palletsprojects.com/) - CLI框架
- [Rich](https://rich.readthedocs.io/) - 终端美化
- [Pydantic](https://docs.pydantic.dev/) - 数据验证

---

**项目版本**: v0.1.0
**完成度**: 42% (Phase 1-3 / Phase 1-7)
**最后更新**: 2025-02-25
**维护者**: Qiuhao
