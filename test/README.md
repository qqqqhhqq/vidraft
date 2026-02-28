# 🧪 Vidraft 测试套件

本目录包含所有测试脚本，用于验证视频生成管线的各个组件。

---

## 📋 测试文件分类

### 🔧 单元测试（零成本）

| 测试文件 | 用途 | 运行命令 |
|---------|------|---------|
| `test_ffmpeg_basic.py` | 测试 FFmpeg 基本功能 | `python test/test_ffmpeg_basic.py` |
| `test_audio_mode.py` | 测试音频模式配置 | `python test/test_audio_mode.py` |
| `test_same_path_fix.py` | 测试相同路径修复 | `python test/test_same_path_fix.py` |

### 🎵 音频测试

| 测试文件 | 用途 | API成本 | 运行命令 |
|---------|------|---------|---------|
| `test_audio_preservation.py` | 验证音频保留功能 | ❌ 零成本 | `python test/test_audio_preservation.py` |
| `test_final_step_with_audio.py` | 测试最后一步+音频 | ❌ 零成本 | `python test/test_final_step_with_audio.py` |
| `test_final_step.py` | 测试视频规格调整 | ❌ 零成本 | `python test/test_final_step.py` |

### 🔄 组件测试

| 测试文件 | 用途 | API成本 | 运行命令 |
|---------|------|---------|---------|
| `test_video_normalize.py` | 测试视频规格调整 | ❌ 零成本 | `python test/test_video_normalize.py` |
| `test_video_assembly.py` | 测试视频组装功能 | ❌ 零成本 | `python test/test_video_assembly.py` |

### 📦 离线/缓存测试

| 测试文件 | 用途 | API成本 | 运行命令 |
|---------|------|---------|---------|
| `test_offline.py` | 离线测试（使用缓存） | ❌ 零成本 | `python test/test_offline.py` |
| `test_pipeline.py` | 智能管线测试 | ❌ 零成本/低成本 | `python test/test_pipeline.py` |

### 🚀 完整流程测试

| 测试文件 | 用途 | API成本 | 运行命令 |
|---------|------|---------|---------|
| `test_full_pipeline_with_audio.py` | 完整管线+音频验证 | ~¥1-2 | `python test/test_full_pipeline_with_audio.py` |
| `test_full_workflow.py` | 完整工作流测试 | ~¥1-2 | `python test/test_full_workflow.py` |
| `test_workflow_debug.py` | 工作流调试 | ~¥1-2 | `python test/test_workflow_debug.py` |
| `test_video_generation.py` | 视频生成测试 | ~¥1-2 | `python test/test_video_generation.py` |

---

## 🎯 推荐测试流程

### 开发阶段（零成本）

```bash
# 1. 基础功能测试
python test/test_ffmpeg_basic.py

# 2. 音频保留验证
python test/test_audio_preservation.py

# 3. 最后一步验证
python test/test_final_step_with_audio.py

# 4. 离线测试（如果有缓存）
python test/test_offline.py
```

### 集成测试（低消耗）

```bash
# 使用缓存数据进行测试
python test/test_pipeline.py
```

### 完整测试（真实API）

```bash
# 生成短视频并验证
python test/test_full_pipeline_with_audio.py
# 选择: 1. 快速测试（零成本）
```

---

## 📊 测试说明

### 核心测试

#### 1. `test_same_path_fix.py` - 单元测试
**目的**: 验证相同路径修复是否有效
- 测试 `_normalize_for_douyin` 相同路径处理
- 测试 `burn_subtitles` 相同路径处理
- 测试 `_add_subtitles` 完整流程

#### 2. `test_audio_preservation.py` - 音频验证
**目的**: 验证音频是否被正确保留
- 检查 Seedance 原始视频包含音频
- 验证视频组装保留音频
- 零成本（使用缓存）

#### 3. `test_final_step_with_audio.py` - 最后一步
**目的**: 验证最终输出正确
- 使用带音频的缓存视频
- 调整为抖音规格（1080x1920, 30fps）
- 验证音频保留

### 离线测试

#### 4. `test_offline.py` - 离线测试
**目的**: 零成本验证所有组件
- 使用缓存数据
- 测试字幕生成
- 测试视频组装器初始化

### 完整流程

#### 5. `test_full_pipeline_with_audio.py` - 完整管线
**目的**: 端到端验证
- 生成视频（~¥1-2）
- 验证音频保留
- 验证最终输出

---

## 🔍 故障排查

### 测试失败时

1. **查看错误信息** - 每个测试都会打印详细的错误
2. **检查缓存** - 运行 `python test/test_pipeline.py` 查看缓存状态
3. **查看日志** - `tail -100 vidraft.log`
4. **FFmpeg 测试** - `python test/test_ffmpeg_basic.py`

### 常见问题

| 问题 | 解决方案 |
|-----|---------|
| 没有缓存 | 先运行一次完整流程生成缓存 |
| FFmpeg 错误 | 运行 `test_ffmpeg_basic.py` 验证安装 |
| 音频丢失 | 运行 `test_audio_preservation.py` 诊断 |
| 相同路径错误 | 已修复，运行 `test_same_path_fix.py` 验证 |

---

## 📚 相关文档

- `../TESTING_GUIDE.md` - 完整测试指南
- `../COST_SAVING.md` - 成本优化指南
- `../AUDIO_PRESERVATION_FIX.md` - 音频修复说明
- `../FFMPEG_TROUBLESHOOTING.md` - FFmpeg 错误诊断

---

## 🎯 快速参考

### 验证修复（最常用）

```bash
# 验证音频保留
python test/test_audio_preservation.py

# 验证相同路径修复
python test/test_same_path_fix.py

# 验证最后一步
python test/test_final_step_with_audio.py
```

### 完整验证

```bash
# 快速测试（零成本）
python test/test_offline.py

# 完整测试（低消耗）
python test/test_full_pipeline_with_audio.py
```

---

**最后更新**: 2026-02-26
**状态**: ✅ 所有测试通过
