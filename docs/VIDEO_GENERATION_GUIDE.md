# ViDraft 视频生成完整指南

## 📋 目录
1. [快速开始](#快速开始)
2. [视频生成方式](#视频生成方式)
3. [当前状态](#当前状态)
4. [分步生成详解](#分步生成详解)
5. [故障排除](#故障排除)

---

## 快速开始

### 方法1: 端到端生成（推荐，需要完整API配置）

```bash
# 激活环境
conda activate vidraft

# 生成15秒视频
vidraft generate "认知失调理论" --duration 15 --output video.mp4

# 生成30秒视频
vidraft generate "锚定效应" --duration 30 --style educational

# 生成60秒视频（完整版）
vidraft generate "沉没成本谬误" --duration 60 --audience "大学生"
```

### 方法2: 分步生成（推荐用于调试）

```bash
# 第1步: 生成文案
vidraft script "认知失调理论" --duration 30 --output script.json

# 第2步: 生成分镜头
vidraft storyboard script.json --output storyboard.json

# 第3步: 渲染视频
vidraft render storyboard.json --output video.mp4
```

---

## 视频生成方式

### 🎯 完整生成流程

```
用户输入概念
    ↓
需求分析 (LLM) → 分析概念、受众、抖音话题
    ↓
文案生成 (LLM) → 6段式抖音爆款文案
    ↓
分镜头设计 (LLM) → 8-20个快节奏镜头
    ↓
视频生成 (万相API) → 每个3-5秒片段
    ↓
音频生成 (TTS API) → 配音
    ↓
视频组装 (FFmpeg) → 合成+字幕+转场
    ↓
最终视频 (1080x1920, 30fps, MP4)
```

### 📊 参数说明

| 参数 | 说明 | 可选值 | 默认值 |
|------|------|--------|--------|
| `--duration` | 视频时长 | 15/30/60秒 | 60 |
| `--style` | 视频风格 | douyin_viral/educational/animation | douyin_viral |
| `--audience` | 目标受众 | 任意文本 | 大学生 |
| `--platform` | 目标平台 | douyin/kuaishou/xiaohongshu | douyin |
| `--output` | 输出路径 | 文件路径 | outputs/videos/时间戳.mp4 |
| `--keep-intermediate` | 保留中间文件 | 标志 | False |
| `--no-cache` | 禁用缓存 | 标志 | False |

---

## 当前状态

### ✅ 已完成并测试通过

1. **需求分析** - LLM调用成功
   - 概念拆解
   - 抖音话题分析
   - 传播策略建议

2. **文案生成** - LLM调用成功
   - 6段式结构（Hook/Pain/Concept/Example/Summary/CTA）
   - 字数控制（15秒=45字，30秒=90字，60秒=180字）
   - 抖音元数据生成

3. **分镜头设计** - LLM调用成功
   - 快节奏分割（2-5秒/镜头）
   - 9:16竖屏优化
   - 转场效果设计

4. **抖音专项工具** - 全部可用
   - 话题标签生成
   - 封面文字设计
   - 标题优化

### ⚠️ 需要API配置

5. **视频生成** - 需要万相2.6 i2v-flash API
   - API端点已配置
   - 状态查询已修复
   - 需要有效API配额

6. **音频生成** - 需要TTS API
   - 百炼TTS集成
   - 支持多种音色

7. **视频组装** - FFmpeg功能完整
   - 视频拼接
   - 字幕烧录
   - 转场效果
   - 格式转换

---

## 分步生成详解

### 第1步: 生成文案

```bash
vidraft script "认知失调理论" --duration 30
```

**生成内容:**
- 标题: 为什么我们总是在为自己的行为找借口？
- 字数: 95字
- 6个段落（Hook/Pain/Concept/Example/Summary/CTA）
- 抖音元数据（标题、标签、封面文字）

**输出文件:**
- `outputs/scripts/认知失调理论_30s.json`

### 第2步: 生成分镜头

```bash
# 方式1: 从文案生成
vidraft storyboard script.json

# 方式2: 直接从概念生成
vidraft storyboard "认知失调理论" --duration 30
```

**生成内容:**
- 8-20个镜头
- 每个镜头包含:
  - 视觉提示（9:16竖屏描述）
  - 音频文本
  - 时长（2-5秒）
  - 镜头类型（特写/中景/远景）
  - 转场效果

**输出文件:**
- `outputs/metadata/req_XXX_storyboard.json`

### 第3步: 生成视频片段

```bash
# 自动调用万相API生成视频
vidraft render storyboard.json --output video.mp4
```

**这个过程会:**
1. 为每个镜头调用万相2.6 i2v-flash API
2. 异步轮询任务状态
3. 下载生成的视频片段
4. 保存到 `outputs/clips/req_XXX/`

### 第4步: 生成音频

```bash
# 自动调用TTS API生成音频
# 包含在 `vidraft render` 命令中
```

**生成内容:**
- 每个镜头的配音
- 使用百炼TTS
- 支持多种音色

### 第5步: 视频组装

```bash
# FFmpeg自动处理
# 包含在 `vidraft render` 命令中
```

**处理内容:**
- 拼接视频片段
- 添加音频
- 烧录字幕（抖音风格大字体）
- 添加转场效果
- 输出规格: 1080x1920, 30fps, H.264, MP4

---

## 故障排除

### 问题1: API密钥未配置

**错误信息:**
```
Invalid API-key provided
```

**解决方法:**
```bash
# 检查.env文件
cat .env | grep BAILIAN_API_KEY

# 确保密钥格式正确（sk-开头）
export BAILIAN_API_KEY="sk-xxxxxxxx"
```

### 问题2: 视频生成失败

**错误信息:**
```
查询状态失败 400: Request method 'GET' is not supported
```

**状态:** ✅ 已修复（v0.1.1+）

**解决方法:**
```bash
# 更新代码
cd /home/qiuhao/works/vidraft
pip install -e .
```

### 问题3: API配额不足

**错误信息:**
```
QuotaExceeded: API quota exceeded
```

**解决方法:**
1. 检查阿里云百炼控制台配额
2. 升级API套餐
3. 或者使用分步生成，手动生成部分视频

### 问题4: FFmpeg未安装

**错误信息:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'ffmpeg'
```

**解决方法:**
```bash
# Ubuntu/Debian
sudo apt-get install ffmpeg

# macOS
brew install ffmpeg

# Conda
conda install ffmpeg -c conda-forge
```

### 问题5: 缓存问题

**症状:** 生成内容不变

**解决方法:**
```bash
# 清除缓存
vidraft cache clear --confirm

# 或禁用缓存生成
vidraft generate "概念" --no-cache
```

---

## 使用建议

### 🎬 推荐工作流

1. **初次使用**
   ```bash
   # 生成15秒短视频测试
   vidraft generate "你的概念" --duration 15
   ```

2. **批量生成**
   ```bash
   # 创建概念列表
   cat concepts.txt
   认知失调理论
   锚定效应
   沉没成本谬误

   # 批量生成
   for concept in $(cat concepts.txt); do
     vidraft generate "$concept" --duration 30 --no-cache
   done
   ```

3. **调试模式**
   ```bash
   # 分步生成，每步检查输出
   vidraft script "概念" --duration 30
   # 检查 script.json

   vidraft storyboard script.json
   # 检查 storyboard.json

   vidraft render storyboard.json
   # 最终视频
   ```

### 💡 优化建议

1. **选择合适时长**
   - 15秒: 快速测试，API成本低
   - 30秒: 标准抖音视频
   - 60秒: 深度讲解，完整内容

2. **优化文案**
   - 使用 `vidraft douyin title` 优化标题
   - 手动编辑生成的文案JSON
   - 调整内容以符合你的风格

3. **利用缓存**
   - 首次生成使用缓存（默认）
   - 修改概念后使用 `--no-cache`
   - 定期清理缓存: `vidraft cache clear`

4. **保留中间文件**
   ```bash
   # 调试时保留中间文件
   vidraft generate "概念" --keep-intermediate

   # 查看生成的片段
   ls outputs/clips/req_*/
   ```

---

## 示例输出

### 文案示例
```json
{
  "title": "学会放弃，才能赢得更多！",
  "word_count": 180,
  "sections": [
    {
      "type": "hook",
      "content": "你有没有发现，有时候坚持反而让你更痛苦？",
      "duration": 3.0
    },
    {
      "type": "pain_point",
      "content": "你是否也经历过...",
      "duration": 7.0
    }
  ]
}
```

### 分镜头示例
```json
{
  "total_shots": 8,
  "aspect_ratio": "9:16",
  "shots": [
    {
      "shot_id": "shot_001",
      "visual_prompt": "竖屏构图，主持人困惑表情特写...",
      "audio_text": "你有没有发现...",
      "duration": 3.0,
      "shot_type": "close_up",
      "transition": {"type": "cut", "duration": 0.2}
    }
  ]
}
```

---

## 下一步

1. **查看生成的文件**
   ```bash
   ls -lh outputs/videos/
   ls -lh outputs/metadata/
   ```

2. **使用抖音工具**
   ```bash
   vidraft douyin trending     # 热门标签
   vidraft douyin cover "概念" # 封面设计
   ```

3. **查看配置**
   ```bash
   vidraft config list
   vidraft cache stats
   ```

---

## 技术支持

- **文档**: `docs/DESIGN.md`
- **配置**: `config.yaml`
- **环境变量**: `.env`
- **日志**: 查看运行日志获取详细信息

---

**祝你创作愉快！** 🎉
