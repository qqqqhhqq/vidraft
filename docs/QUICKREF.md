# ViDraft 快速参考卡

## 🚀 30秒上手

```bash
# 1. 安装
pip install vidraft

# 2. 配置API Key
export DASHSCOPE_API_KEY="sk-xxxxxxxx"

# 3. 生成视频
vidraft generate "认知失调理论"
```

✅ 完成！视频已生成在当前目录。

---

## 📝 常用命令

### 生成视频

```bash
# 最简单
vidraft generate "概念名称"

# 指定时长（15/30/60秒）
vidraft generate "概念" --duration 30

# 交互式模式
vidraft interactive

# 查看帮助
vidraft generate --help
```

### 分步生成

```bash
# 1. 文案
vidraft script "概念" --output script.json

# 2. 分镜头
vidraft storyboard script.json --output storyboard.json

# 3. 视频
vidraft render storyboard.json --output video.mp4
```

### 抖音功能

```bash
# 生成话题标签
vidraft douyin tags "认知失调"

# 生成封面文字
vidraft douyin cover "认知失调"
```

### 配置管理

```bash
# 查看配置
vidraft config list

# 设置配置
vidraft config set api_key "sk-xxxx"
vidraft config set resolution 720P

# 缓存管理
vidraft cache clear
vidraft cache stats
```

---

## 🎬 视频规格

| 参数 | 抖音标准 | 命令参数 |
|------|---------|---------|
| 分辨率 | 1080×1920 | `--resolution 1080P` |
| 宽高比 | 9:16 | 默认 |
| 时长 | 15/30/60秒 | `--duration 60` |
| 帧率 | 30fps | 默认 |
| 格式 | MP4 (H.264) | 默认 |

---

## 💰 成本参考

| 时长 | 镜头数 | 720P成本 | 1080P成本 |
|------|--------|---------|----------|
| 15秒 | ~5个 | ~15元 | ~25元 |
| 30秒 | ~10个 | ~30元 | ~50元 |
| 60秒 | ~20个 | ~60元 | ~100元 |

**省钱技巧**：
- ✅ 使用 `--resolution 720P`
- ✅ 启用缓存（默认开启）
- ✅ 使用更短的时长

---

## 📂 输出文件

```
当前目录/
├── concept.mp4              # 最终视频
└── concept_metadata.json    # 元数据

# 元数据包含：
{
  "video_title": "视频标题",
  "video_description": "视频描述",
  "hashtags": ["#标签1", "#标签2"],
  "cover_text": "封面文字",
  "upload_checklist": {...}
}
```

---

## ❓ 常见问题

### Q: 如何获取API Key？
```bash
# 访问阿里百炼平台
https://bailian.console.aliyun.com/

# 创建API Key后，设置环境变量
export DASHSCOPE_API_KEY="sk-xxxxxxxx"
```

### Q: 视频是横屏的？
```bash
# 确保使用抖音平台
vidraft generate "概念" --platform douyin

# 或配置默认平台
vidraft config set platform douyin
```

### Q: 生成失败？
```bash
# 开启调试模式
vidraft --debug generate "概念"

# 检查API Key
vidraft config list | grep api_key

# 清除缓存重试
vidraft cache clear
```

### Q: 如何降低成本？
```bash
# 使用720P
vidraft generate "概念" --resolution 720P

# 使用更短时长
vidraft generate "概念" --duration 30

# 启用缓存
vidraft config set cache_enabled true
```

---

## 🎯 实用技巧

### 批量生成系列视频

```bash
# 创建概念列表文件
cat > concepts.txt << EOF
认知失调理论
锚定效应
社会认同原理
互惠原理
EOF

# 批量生成
cat concepts.txt | while read concept; do
  vidraft generate "$concept" --duration 30
done
```

### 仅生成文案（手动剪辑）

```bash
# 生成文案
vidraft script "概念" --output script.json

# 提取文案文本
cat script.json | jq -r '.script.full_text' > script.txt

# 提取分镜头描述
cat script.json | jq -r '.storyboard.shots[].visual_prompt' > shots.txt
```

### 测试API连接

```bash
# 测试LLM
vidraft test llm --prompt "测试"

# 测试视频生成
vidraft test video --prompt "竖屏构图，人物特写"

# 测试音频生成
vidraft test audio --text "这是一个测试"
```

---

## 📚 更多文档

- **[完整使用指南](docs/USAGE.md)** - 详细说明
- **[设计文档](docs/DESIGN.md)** - 系统架构
- **[问题排查](docs/WANXIANG_API_TROUBLESHOOTING.md)** - API问题

---

## 🆘 获取帮助

```bash
# 查看帮助
vidraft --help
vidraft generate --help
vidraft douyin --help

# 查看版本
vidraft --version

# 查看配置
vidraft config list
```

---

**提示**：首次使用建议运行 `vidraft interactive` 进入交互式模式！
