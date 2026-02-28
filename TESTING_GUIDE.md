# 低成本测试指南

## 🎯 目标
在开发和测试期间**零API消耗**，只在最终生成时才调用真实API。

---

## 💡 测试策略

### 1. 离线测试模式（推荐用于开发）

**特点：**
- ✅ 零API消耗
- ✅ 使用缓存数据
- ✅ 快速验证代码逻辑
- ⚠️  需要至少运行一次完整流程生成缓存

**使用方法：**
```bash
# 运行离线测试
python test_offline.py
```

**测试内容：**
- ✅ 分镜头数据加载
- ✅ 字幕生成逻辑
- ✅ 视频组装器初始化
- ✅ 缓存健康检查

---

### 2. 缓存优先模式（推荐用于调试）

**特点：**
- ✅ 优先使用缓存
- ✅ 只在缓存miss时调用API
- ✅ 逐步生成完整缓存

**使用方法：**
```bash
# 启用缓存（默认已启用）
python -m src.main generate "认知失调理论" --duration 15

# 第二次运行相同请求会使用缓存
python -m src.main generate "认知失调理论" --duration 15
```

**缓存位置：**
```
cache/
├── scripts/         # 文案缓存
├── storyboards/     # 分镜头缓存
├── clips/          # 视频缓存
└── images/         # 首帧图缓存
```

---

### 3. 最小化测试模式

**特点：**
- 只测试修改的组件
- 使用mock数据
- 单元测试级别

**示例测试脚本：**
```python
# test_specific_component.py
import asyncio
from src.processors.subtitle_generator import SubtitleGenerator

async def test_subtitle_only():
    """只测试字幕生成，不调用其他API。"""
    gen = SubtitleGenerator()

    # 使用测试数据
    shots = [
        {"duration": 3.0, "subtitle": {"text": "测试字幕", "style": "large_bold"}},
        {"duration": 2.0, "subtitle": {"text": "第二段", "style": "normal"}},
    ]

    import tempfile
    output_file = Path(tempfile.mkdtemp()) / "test.ass"
    gen.generate_ass(shots, str(output_file))

    print(f"✅ 字幕文件生成: {output_file}")

asyncio.run(test_subtitle_only())
```

---

## 🛠️ 开发工作流

### 阶段1：首次生成（一次性API消耗）

```bash
# 运行一次完整流程，生成缓存
python -m src.main generate "认知失调理论" --duration 15
```

**消耗：**
- LLM API: 2次（文案+分镜头）
- 图像生成: ~5次
- 视频生成: ~5次
- TTS API: 0次（使用Seedance音频）

**产出：**
- 完整的缓存数据
- 可用于后续离线测试

---

### 阶段2：离线开发（零消耗）

```bash
# 使用缓存数据测试代码修改
python test_offline.py
```

**优势：**
- 快速验证代码逻辑
- 修改字幕样式、过渡效果等
- 测试视频组装逻辑
- 无任何API消耗

---

### 阶段3：最终验证（最小API消耗）

```bash
# 只在必要时重新生成特定组件
# 例如：只重新生成视频，使用缓存的文案和分镜头
python -m src.main generate "认知失调理论" --duration 15 --no-cache
```

---

## 📊 成本对比

| 测试方式 | API调用次数 | 成本估算 |
|---------|------------|---------|
| **完整流程（10次）** | ~120次 | ~¥5-10 |
| **缓存优先（10次）** | ~12次 | ~¥0.5-1 |
| **离线测试（无限次）** | 0次 | ¥0 |

---

## 🔧 实用技巧

### 1. 复用缓存数据

```python
# 在代码中直接加载缓存
from pathlib import Path
import json

cache_file = Path("cache/storyboards/xxx.json")
with open(cache_file) as f:
    storyboard_data = json.load(f)

# 用于测试
storyboard = Storyboard(**storyboard_data)
```

### 2. 验证缓存命中

```bash
# 检查缓存大小
du -sh cache/

# 查看缓存文件数量
find cache -name "*.json" | wc -l
```

### 3. 选择性清除缓存

```bash
# 只清除视频缓存（保留文案和分镜头）
rm -rf cache/clips/*

# 只清除图像缓存
rm -rf cache/images/*

# 清除所有缓存
rm -rf cache/*
```

---

## 🧪 单元测试示例

### 测试字幕生成器

```python
# test_subtitle.py
import asyncio
from src.processors.subtitle_generator import SubtitleGenerator

async def test():
    gen = SubtitleGenerator()
    shots = [
        {"duration": 3.0, "subtitle": {"text": "测试", "style": "large_bold"}},
    ]

    import tempfile
    output = Path(tempfile.mkdtemp()) / "test.ass"
    gen.generate_ass(shots, str(output))
    print(f"✅ 测试通过: {output}")

asyncio.run(test())
```

### 测试视频组装逻辑

```python
# test_assembler.py
from src.processors.video_assembler import VideoAssembler

def test():
    assembler = VideoAssembler()
    print(f"✅ 初始化成功")
    print(f"   分辨率: {assembler.douyin_specs.resolution}")
    print(f"   编码器: {assembler.douyin_specs.codec}")

test()
```

---

## 📝 最佳实践

1. **开发阶段**：使用 `test_offline.py` 进行快速迭代
2. **调试阶段**：使用缓存数据，只修改代码逻辑
3. **集成测试**：使用缓存优先模式，最小化API调用
4. **最终验证**：只在确认所有逻辑正确后，才运行完整流程

---

## 🎉 总结

**推荐的开发流程：**

```bash
# 1. 首次运行（生成缓存）- 消耗API
python -m src.main generate "测试概念" --duration 15

# 2. 离线开发（零消耗）- 修改代码
python test_offline.py

# 3. 单元测试（零消耗）- 测试组件
python test_subtitle.py
python test_assembler.py

# 4. 最终验证（最小消耗）- 只在必要时
python -m src.main generate "最终概念" --duration 30
```

这样可以将开发和测试阶段的API消耗降低**90%以上**！
