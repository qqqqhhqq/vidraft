# ViDraft - AI视频生成工作流系统设计文档

## 1. 系统概述

### 1.1 项目背景
ViDraft是一个基于阿里百炼平台的AI视频生成CLI工具，专注于**抖音平台教育类视频**的自动化生产，特别是心理学、认知科学、社会学、经济学等学科概念的视觉化呈现。

### 1.2 核心价值
- **降低教育视频制作成本**：自动化脚本编写、分镜设计、视频生成
- **标准化生产流程**：可复用的工作流，保证质量一致性
- **抖音平台优化**：完全符合抖音视频规格，最大化传播效果
- **快速迭代**：从概念到视频的快速转换

### 1.3 目标用户
- 抖音教育内容创作者
- 知识博主
- 在线教育机构
- 科普工作者

### 1.4 抖音平台专项优化

#### 抖音视频规格标准
```yaml
视频规格:
  分辨率: 1080×1920 (9:16竖屏)  # 最佳比例，全屏无黑边
  备选分辨率: 720×1280         # 流畅播放
  格式: MP4 (H.264编码)
  帧率: 30fps (标准) / 60fps (运动场景)
  码率: 8-12 Mbps (1080P)
  时长:
    - 普通用户: 15-60秒
    - 认证账号: 最长15分钟
  文件大小: ≤4GB (建议≤200MB)

音频规格:
  格式: AAC / MP3
  采样率: 44.1kHz / 48kHz
  比特率: 128-320 kbps
  声道: 立体声

字幕规范:
  位置: 画面中下部，避开底部操作区
  字体: 思源黑体 / 苹方
  字号: 60-80px (1080P基准)
  颜色: 白色+黑色描边
  背景: 半透明黑色底(可选)

内容规范:
  前3秒: 必须抓眼球（黄金3秒法则）
  节奏: 快节奏，每2-3秒切换镜头
  互动: 引导点赞、评论、关注
  封面: 清晰醒目，文字≤8字
  话题: 3-5个相关话题标签
```

#### 抖音爆款内容特征

**黄金3秒法则**：
```python
HOOK_PATTERNS = [
    "提问引发好奇",  # "你是否想过..."
    "数据震撼",      # "90%的人都不知道..."
    "矛盾冲突",      # "明明很努力，却..."
    "利益承诺",      # "学会这招，效率提升10倍"
    "场景代入",      # "当你在考场上遇到..."
]
```

**抖音化叙事结构**：
```yaml
抖音视频结构 (60秒为例):
  0-3秒: 黄金开场 - 抓眼球，制造悬念
  3-15秒: 痛点阐述 - 描述问题，引发共鸣
  15-40秒: 核心知识 - 解释概念，给出方案
  40-50秒: 实例演示 - 具体案例，验证效果
  50-57秒: 总结升华 - 强化记忆，提供价值
  57-60秒: 引导互动 - 点赞关注，下次再见
```

**视觉风格适配**：
- **快节奏剪辑**：每2-3秒切换一次镜头
- **动态字幕**：关键词放大、动画效果
- **色彩鲜明**：高饱和度，视觉冲击力强
- **竖屏构图**：主体居中，上下留白放字幕
- **音效配合**：转场音效、背景音乐（版权合规）

**话题标签策略**：
```python
HASHTAG_CATEGORIES = {
    "核心话题": ["#心理学", "#认知科学", "#社会学"],
    "目标受众": ["#大学生", "#职场新人", "#自我提升"],
    "内容类型": ["#知识科普", "#干货分享", "#学习技巧"],
    "热门标签": ["#抖音小助手", "#上热门"]  # 慎用
}
```

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        CLI Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Command    │  │  Interactive │  │    Config    │      │
│  │   Parser     │  │     Mode     │  │   Manager    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                   Orchestration Layer                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Workflow   │  │   Progress   │  │    Cache     │      │
│  │ Controller   │  │   Monitor    │  │   Manager    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                      Core Processing                         │
│  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌─────────┐  │
│  │ Analyzer  │→│Script     │→│Storyboard │→│Generators│  │
│  │           │  │Writer     │  │Designer   │  │         │  │
│  └───────────┘  └───────────┘  └───────────┘  └────┬────┘  │
│                                                  │         │
│  ┌──────────────────────────────────────────────┴─────┐   │
│  │              Video Assembler & Post-Process         │   │
│  └────────────────────────────────────────────────────┘   │
└───────────────────────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                   External Services                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Bailian LLM │  │  Bailian     │  │  TTS Service │      │
│  │   (Qwen)     │  │  Video Gen   │  │              │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 数据流图

```
User Input (概念 + 需求)
    │
    ▼
┌─────────────────┐
│  Demand Analyzer│ → 提取: 概念、受众、时长、风格
└────────┬────────┘
         ▼
┌─────────────────┐
│  Script Writer  │ → 生成: 完整文案（带结构标记）
└────────┬────────┘
         ▼
┌─────────────────┐
│ Storyboard      │ → 拆分: N个镜头 (画面描述 + 配音 + 时长)
│   Designer      │
└────────┬────────┘
         ▼
    ┌────┴────┐
    │  并发生成 │
    ▼         ▼
┌────────┐ ┌────────┐
│ Video  │ │ Audio  │
│  Gen   │ │  Gen   │
└───┬────┘ └────┬───┘
    │           │
    ▼           ▼
┌─────────────────┐
│  Video          │ → 合成: 视频 + 音频 + 字幕 + 转场
│  Assembler      │
└────────┬────────┘
         ▼
    Final Video
```

## 3. 核心模块详细设计

### 3.1 需求分析器 (DemandAnalyzer)

#### 职责
- 解析用户输入
- 提取关键概念和约束条件
- 生成结构化需求报告
- **抖音优化**：分析话题热度，确定传播策略

#### 输入格式
```python
{
    "concept": "认知失调理论",
    "requirements": {
        "duration": 60,            # 抖音标准时长
        "target_audience": "大学生",
        "style": "教育科普",
        "tone": "专业但不晦涩",
        "platform": "douyin"       # 指定平台
    }
}
```

#### 输出格式
```python
{
    "analysis_id": "uuid",
    "concepts": [
        {
            "name": "认知失调",
            "definition": "...",
            "key_points": ["...", "..."]
        }
    ],
    "narrative_structure": {
        "type": "douyin_viral",      # 抖音爆款结构
        "sections": ["黄金开场", "痛点阐述", "核心知识", "实例演示", "总结升华", "引导互动"]
    },
    "visual_style": {
        "type": "dynamic_vivid",     # 抖音风格：动态鲜明
        "color_scheme": "high_contrast",  # 高对比度
        "animation_style": "fast_transition"  # 快节奏转场
    },
    "estimated_duration": 60,
    "complexity_level": "intermediate",
    "douyin_optimization": {
        "hook_strategy": "question_curiosity",  # 开场策略
        "hashtag_suggestions": ["#心理学", "#认知科学", "#自我提升"],
        "cta_placement": "end"  # 引导互动位置
    }
}
```

#### LLM Prompt设计
```
你是一个教育内容分析师。请分析以下学科概念，提供视频制作建议：

概念：{concept}
目标受众：{target_audience}
时长：{duration}秒

请提供：
1. 核心概念拆解（3-5个关键点）
2. 建议的叙事结构
3. 画面风格建议
4. 预估各部分时长分配

输出JSON格式。
```

### 3.2 文案生成器 (ScriptWriter)

#### 职责
- 根据需求分析结果生成视频文案
- 控制文案节奏和时长
- 标注关键视觉提示
- **抖音优化**：生成爆款文案模板，包含开场吸引点

#### 抖音文案生成策略

**时长控制**：
- 15秒版本：极限压缩，只讲一个核心点
- 30秒版本：完整叙事，包含开场+核心+总结
- 60秒版本：深入讲解，包含案例分析

**文案模板**：
```python
DOUYIN_SCRIPT_TEMPLATE = """
【开场 0-3秒】{hook}  # 制造悬念/引发好奇

【痛点 3-10秒】{pain_point}  # 描述问题，引发共鸣

【方案 10-40秒】{solution}  # 核心知识解释

【实例 40-50秒】{example}  # 具体案例验证

【总结 50-57秒】{summary}  # 强化记忆点

【互动 57-60秒】{cta}  # 点赞关注引导
"""
```

#### 输入
```python
{
    "analysis": {...},  # 需求分析结果
    "script_options": {
        "duration": 60,  # 抖音标准时长
        "include_examples": True,
        "language_style": "colloquial",  # 口语化表达
        "humor_level": "medium",
        "platform": "douyin"
    }
}
```

#### 输出
```python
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
            "duration": 3,
            "visual_cue": "人物困惑表情特写",
            "subtitle_style": "large_bold"  # 字幕样式
        },
        {
            "section_id": "s2",
            "type": "pain_point",
            "content": "明明知道错了，却找各种理由辩解...",
            "duration": 7,
            "visual_cue": "内心挣扎场景",
            "subtitle_style": "normal"
        },
        {
            "section_id": "s3",
            "type": "concept",
            "content": "这就是心理学家费斯廷格提出的认知失调理论",
            "duration": 15,
            "visual_cue": "理论图解动画",
            "subtitle_style": "highlight"  # 关键词高亮
        }
        # ... 更多章节
    ],
    "full_text": "完整文案...",
    "douyin_metadata": {
        "suggested_title": "为什么你死活不肯认错？",
        "description": "3分钟看懂认知失调，别再被自己的大脑骗了！",
        "hashtags": ["#心理学", "#认知科学", "#自我提升", "#干货"],
        "cover_text": "认知失调\n你的大脑在撒谎"
    }
}
```

#### Prompt模板策略（抖音优化版）
- **Hook（开场0-3秒）**：提问/数据/矛盾/利益承诺
- **Pain Point（痛点3-10秒）**：描述问题，引发共鸣
- **Concept（概念10-30秒）**：清晰定义+视觉化比喻
- **Example（实例30-45秒）**：具体场景演示
- **Summary（总结45-57秒）**：强化记忆点
- **CTA（互动57-60秒）**：点赞关注引导

### 3.3 分镜头设计器 (StoryboardDesigner)

#### 职责
- 将文案拆分为可执行的视频镜头
- 为每个镜头生成画面描述（用于视频生成API）
- 设计镜头间转场效果
- **抖音优化**：快速节奏，每2-3秒切换，竖屏构图

#### 镜头拆分策略（抖音版）
```python
# 基于抖音特性的拆分规则
DOUYIN_SHOT_RULES = {
    "min_duration": 2,      # 抖音最短2秒（快速剪辑）
    "max_duration": 5,      # 抖音最长5秒（保持注意力）
    "optimal_duration": 3,  # 最佳3秒（黄金节奏）
    "transition_time": 0.3  # 快速转场
}

# 抖音拆分触发条件
DOUYIN_SPLIT_TRIGGERS = [
    "话题转换",
    "新概念引入",
    "场景变化",
    "强调重点",
    "情感转折",
    "数据展示"
]
```

#### 输出格式（抖音优化版）
```python
{
    "storyboard_id": "uuid",
    "script_id": "uuid",
    "total_shots": 20,  # 抖音需要更多镜头切换
    "aspect_ratio": "9:16",  # 竖屏
    "shots": [
        {
            "shot_id": "shot_001",
            "sequence": 1,
            "visual_prompt": "竖屏构图，人物困惑表情特写，高对比度，抖音风格，快速剪辑，居中构图，上下留白放字幕",
            "audio_text": "你有没有发现，人越聪明，越难认错？",
            "duration": 3.0,
            "shot_type": "close_up",  # 特写
            "camera": "eye_level",
            "transition": {
                "type": "cut",  # 快速切换
                "duration": 0.2
            },
            "style_tags": ["抖音风", "高饱和度", "快节奏"],
            "subtitle": {
                "text": "人越聪明，越难认错？",
                "style": "large_bold",
                "animation": "pop_in"
            }
        }
        # ... 更多镜头
    ],
    "total_duration": 60.0,
    "metadata": {
        "aspect_ratio": "9:16",
        "resolution": "1080x1920",
        "fps": 30,
        "estimated_generation_time": 600
    }
}
### 3.4 视频生成客户端 (VideoGeneratorClient)

#### 职责
- 与百炼万相2.6 i2v API交互
- 管理异步生成任务
- 实现重试和错误恢复
- **抖音优化**：生成9:16竖屏视频，适配万相2.6多镜头功能

#### 万相2.6 i2v API集成（抖音版）

**模型选择**：
```python
# 万相2.6系列模型对比
MODELS = {
    "wan2.6-i2v": {
        "name": "万相2.6 标准版",
        "features": ["有声视频", "多镜头叙事", "声画同步"],
        "resolution": ["720P", "1080P"],
        "duration": "2-15秒（整数）",
        "price": "0.6元/秒(720P), 1元/秒(1080P)",
        "use_case": "高质量视频生成"
    },
    "wan2.6-i2v-flash": {
        "name": "万相2.6 极速版",
        "features": ["有声视频", "多镜头叙事", "声画同步"],
        "resolution": ["720P", "1080P"],
        "duration": "2-15秒（整数）",
        "price": "更低价格",
        "use_case": "高性价比，推荐用于批量生成"
    }
}

# 抖音视频推荐使用 wan2.6-i2v-flash（性价比高）
RECOMMENDED_MODEL = "wan2.6-i2v-flash"
```

**API客户端实现**：
```python
import requests
import asyncio
import time
from typing import Optional, Dict, Any

class WanxiangVideoClient:
    def __init__(self, api_key: str, model: str = "wan2.6-i2v-flash"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://dashscope.aliyuncs.com/api/v1"

    async def generate_video(
        self,
        prompt: str,
        img_url: str,
        duration: int = 5,
        resolution: str = "720P",
        audio_url: Optional[str] = None
    ) -> str:
        """
        生成抖音视频片段

        Args:
            prompt: 画面描述（建议包含"竖屏构图"、"抖音风格"）
            img_url: 首帧图像URL（公网可访问）
            duration: 视频时长（秒），可选2-15的整数
            resolution: 分辨率（720P或1080P）
            audio_url: 音频URL（可选）

        Returns:
            task_id: 任务ID

        Raises:
            Exception: API调用失败
        """
        url = f"{self.base_url}/services/aigc/video-generation/video-synthesis"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "X-DashScope-Async": "enable",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "input": {
                "prompt": prompt,
                "img_url": img_url
            },
            "parameters": {
                "resolution": resolution,
                "duration": duration,
                "prompt_extend": True,
                "shot_type": "multi"
            }
        }

        # 可选：添加音频
        if audio_url:
            payload["input"]["audio_url"] = audio_url
            payload["parameters"]["audio"] = True

        response = requests.post(url, headers=headers, json=payload)
        result = response.json()

        if response.status_code == 200:
            return result["output"]["task_id"]
        else:
            raise Exception(f"创建任务失败: {result.get('message', 'Unknown error')}")

    async def wait_for_completion(
        self,
        task_id: str,
        timeout: int = 600,
        poll_interval: int = 15
    ) -> Dict[str, Any]:
        """
        等待任务完成

        Args:
            task_id: 任务ID
            timeout: 超时时间（秒）
            poll_interval: 轮询间隔（秒），建议15秒

        Returns:
            包含视频URL的字典

        Raises:
            TimeoutError: 任务超时
            Exception: 任务失败
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            result = await self.query_status(task_id)
            status = result["output"]["task_status"]

            if status == "SUCCEEDED":
                return {
                    "video_url": result["output"]["video_url"],
                    "video_url_expires_at": result["output"].get("video_url_expires_at"),
                    "task_id": task_id
                }
            elif status == "FAILED":
                raise Exception(f"任务失败: {result.get('message', 'Unknown error')}")

            await asyncio.sleep(poll_interval)

        raise TimeoutError(f"任务超时: {task_id}")

    async def query_status(self, task_id: str) -> Dict[str, Any]:
        """查询任务状态"""
        url = f"{self.base_url}/tasks/{task_id}"

        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }

        response = requests.get(url, headers=headers)
        return response.json()

    async def generate_and_download(
        self,
        prompt: str,
        img_url: str,
        output_path: str,
        duration: int = 5,
        resolution: str = "720P"
    ) -> str:
        """
        生成视频并下载到本地

        Args:
            prompt: 画面描述
            img_url: 首帧图像URL
            output_path: 输出文件路径
            duration: 视频时长
            resolution: 分辨率

        Returns:
            output_path: 本地文件路径
        """
        # 创建任务
        task_id = await self.generate_video(prompt, img_url, duration, resolution)

        # 等待完成
        result = await self.wait_for_completion(task_id)
        video_url = result["video_url"]

        # 下载视频
        response = requests.get(video_url)
        with open(output_path, 'wb') as f:
            f.write(response.content)

        return output_path
```

**重要注意事项**：

1. **异步调用必须设置**：`X-DashScope-Async: enable` 是必须的请求头
2. **任务ID有效期**：task_id 和 video_url 的有效期都是24小时
3. **轮询间隔**：建议15秒轮询一次，避免频繁查询
4. **视频URL有效期**：任务成功后返回的video_url有效期为24小时，务必及时下载
5. **公网URL**：img_url 和 audio_url 必须是公网可访问的地址
6. **时长限制**：duration 必须是2-15之间的整数
7. **分辨率选择**：720P性价比更高，1080P质量更好但价格更高
8. **prompt长度**：不超过2100个字符（每个汉字/字母/数字计为1个字符）

#### 万相2.6 API调用示例（抖音优化）

**创建视频生成任务**：
```python
import requests
import json

def create_video_task(api_key: str, prompt: str, img_url: str, duration: int = 5):
    """
    创建万相2.6图生视频任务

    Args:
        api_key: DashScope API Key
        prompt: 画面描述（支持中英文，长度不超过2100字符）
        img_url: 首帧图像URL（公网可访问）
        duration: 视频时长（秒），可选值: 2, 3, 4, 5, 6, ..., 15

    Returns:
        task_id: 任务ID，用于查询结果
    """
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/video-generation/video-synthesis"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "X-DashScope-Async": "enable",  # 必须设置，表示异步调用
        "Content-Type": "application/json"
    }

    payload = {
        "model": "wan2.6-i2v",  # 或 wan2.6-i2v-flash（性价比更高）
        "input": {
            "prompt": prompt,
            "img_url": img_url
            # audio_url: 可选，如果需要自定义音频
        },
        "parameters": {
            "resolution": "720P",  # 可选值: "720P", "1080P"
            "prompt_extend": True,  # 智能改写prompt（推荐开启）
            "duration": duration,
            "shot_type": "multi"   # 多镜头模式（wan2.6特有功能）
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    result = response.json()

    if response.status_code == 200:
        return result["output"]["task_id"]
    else:
        raise Exception(f"API调用失败: {result}")
```

**查询任务状态**：
```python
def query_task_status(api_key: str, task_id: str):
    """
    查询视频生成任务状态

    Args:
        api_key: DashScope API Key
        task_id: 任务ID

    Returns:
        dict: 包含任务状态和视频URL（如果完成）
    """
    url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    response = requests.get(url, headers=headers)
    return response.json()

# 任务状态流转
# PENDING（排队中）→ RUNNING（处理中）→ SUCCEEDED（成功）/ FAILED（失败）

# 使用示例
task_id = create_video_task(
    api_key="your-api-key",
    prompt="竖屏构图，人物困惑表情特写，抖音风格，高对比度，快节奏",
    img_url="https://example.com/frame.jpg",
    duration=5
)

# 轮询查询结果
import time
while True:
    result = query_task_status(api_key="your-api-key", task_id=task_id)
    status = result["output"]["task_status"]

    if status == "SUCCEEDED":
        video_url = result["output"]["video_url"]
        print(f"视频生成成功: {video_url}")
        # 注意：video_url有效期为24小时，请及时下载
        break
    elif status == "FAILED":
        print(f"视频生成失败: {result.get('message', 'Unknown error')}")
        break
    else:
        print(f"任务状态: {status}, 继续等待...")
        time.sleep(15)  # 建议轮询间隔15秒
```

**抖音风格Prompt示例**：
```python
DOUYIN_STYLE_PROMPTS = {
    "人物特写": "竖屏构图，人物{emotion}表情特写，高对比度，抖音风格，快速剪辑，居中构图，上下留白放字幕",
    "场景演示": "竖屏9:16构图，{scene}场景，明亮灯光，高饱和度色彩，抖音科普风格，细节清晰",
    "抽象概念": "竖屏构图，{concept}概念的视觉化呈现，抽象动画风格，色彩鲜艳，动态效果，抖音教育视频风格",
    "数据展示": "竖屏构图，{data}数据可视化，动态图表，高对比度，清晰的文字标注，抖音数据可视化风格"
}
```

#### 重试策略（抖音版）
```python
RETRY_POLICY = {
    "max_attempts": 3,
    "backoff_factor": 2,
    "retryable_errors": [
        "RateLimitError",
        "TimeoutError",
        "ServiceUnavailable"
    ]
}
```

### 3.5 音频生成客户端 (AudioGeneratorClient)

#### 职责
- 文本转语音（TTS）
- 音频后处理（音量标准化、降噪）
- 背景音乐混合（可选）

#### 音频参数配置
```python
AUDIO_CONFIG = {
    "default_voice": "zhixiaobai",
    "rate": 1.0,
    "pitch": 1.0,
    "volume": 1.0,
    "format": "mp3",
    "sample_rate": 22050,
    "output_dir": "./outputs/audio"
}
```

#### 输出格式
```python
{
    "audio_id": "uuid",
    "text": "...",
    "duration": 6.5,
    "file_path": "./outputs/audio/shot_001.mp3",
    "metadata": {
        "voice": "zhixiaobai",
        "sample_rate": 22050,
        "size_bytes": 102400
    }
}
```

### 3.6 视频组装器 (VideoAssembler)

#### 职责
- 使用ffmpeg合成最终抖音视频
- 添加动态字幕（抖音风格）
- 应用快速转场效果
- 音视频同步
- **抖音优化**：输出9:16竖屏视频，符合抖音规格

#### 组装流程（抖音版）
```python
1. 对齐音视频时长
2. 生成抖音风格字幕（大字体、关键词高亮、动画效果）
3. 应用快速转场（0.2-0.3秒）
4. 添加背景音乐（可选，注意版权）
5. 导出9:16竖屏视频（H.264编码，MP4格式）
```

#### FFmpeg命令示例（抖音标准）
```bash
# 抖音视频拼接 + 字幕 + 音频
ffmpeg \
  -f concat -safe 0 -i file_list.txt \
  -i audio_track.mp3 \
  -vf "subtitles=subtitles.srt:force_style='FontName=思源黑体,FontSize=80,PrimaryColour=&HFFFFFF,OutlineColour=&H80000000,BorderStyle=1,Outline=3'" \
  -c:v libx264 -preset medium -crf 23 \
  -c:a aac -b:a 128k \
  -s 1080x1920 -aspect 9:16 \
  -r 30 \
  -movflags +faststart \
  output_douyin.mp4
```

#### 抖音字幕样式配置
```python
DOUYIN_SUBTITLE_STYLES = {
    "large_bold": {
        "font": "思源黑体 Bold",
        "size": 80,
        "color": "white",
        "outline": 3,
        "outline_color": "black",
        "position": "bottom",
        "animation": "pop_in"
    },
    "highlight": {
        "font": "思源黑体 Bold",
        "size": 90,
        "color": "#FFD700",  # 金色
        "outline": 3,
        "outline_color": "black",
        "background": "#80000000",  # 半透明黑色底
        "animation": "scale_up"
    },
    "normal": {
        "font": "思源黑体",
        "size": 70,
        "color": "white",
        "outline": 2,
        "outline_color": "black",
        "position": "bottom"
    }
}
```

#### 转场效果配置（抖音快节奏版）
```python
DOUYIN_TRANSITIONS = {
    "cut": {
        "type": "cut",  # 直接切换，最快
        "duration": 0
    },
    "fade": {
        "type": "crossfade",
        "duration": 0.3,  # 快速淡入淡出
        "ffmpeg_filter": "xfade=transition=fade:duration=0.3:offset=0.15"
    },
    "zoom": {
        "type": "zoom",
        "duration": 0.3,
        "description": "快速缩放转场"
    },
    "slide": {
        "type": "slide",
        "duration": 0.3,
        "ffmpeg_filter": "xfade=transition=slideleft:duration=0.3"
    }
}
```

#### 抖音视频输出规范
```python
DOUYIN_OUTPUT_SPEC = {
    "resolution": "1080x1920",  # 9:16竖屏
    "aspect_ratio": "9:16",
    "fps": 30,
    "codec": "libx264",
    "preset": "medium",  # 编码速度/质量平衡
    "crf": 23,  # 质量控制（18-28，越小质量越高）
    "audio_codec": "aac",
    "audio_bitrate": "128k",
    "format": "mp4",
    "movflags": "+faststart"  # 优化网络播放
}
```

### 3.7 工作流编排器 (WorkflowOrchestrator)

#### 职责
- 协调整个生成流程
- 管理任务状态
- 处理错误和重试
- 显示进度

#### 状态机设计
```python
class WorkflowState(Enum):
    INIT = "initialized"
    ANALYZING = "analyzing_demand"
    SCRIPTING = "generating_script"
    STORYBOARDING = "designing_storyboard"
    GENERATING_VIDEO = "generating_video_clips"
    GENERATING_AUDIO = "generating_audio"
    ASSEMBLING = "assembling_final_video"
    COMPLETED = "completed"
    FAILED = "failed"
```

#### 缓存策略
```python
# 基于内容hash的缓存
cache_key = hashlib.md5(
    f"{concept}_{duration}_{style}".encode()
).hexdigest()

# 缓存层级
CACHE_LEVELS = {
    "analysis": "./cache/analysis",
    "script": "./cache/scripts",
    "storyboard": "./cache/storyboards",
    "video_clips": "./cache/clips",
    "audio": "./cache/audio"
}
```

## 4. 数据模型设计

### 4.1 核心数据结构

```python
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from enum import Enum

class ShotType(str, Enum):
    SCENE = "scene"           # 场景镜头
    CLOSE_UP = "close_up"     # 特写
    MEDIUM = "medium_shot"    # 中景
    WIDE = "wide_shot"        # 远景
    GRAPHIC = "graphic"       # 图形动画
    TEXT = "text_overlay"     # 文字叠加

class TransitionType(str, Enum):
    CUT = "cut"
    FADE = "fade"
    DISSOLVE = "dissolve"
    SLIDE = "slide"
    ZOOM = "zoom"

class SectionType(str, Enum):
    HOOK = "hook"
    CONCEPT = "concept"
    EXAMPLE = "example"
    APPLICATION = "application"
    CONCLUSION = "conclusion"

class Concept(BaseModel):
    name: str
    definition: str
    key_points: List[str]
    difficulty_level: str

class Section(BaseModel):
    section_id: str
    type: SectionType
    content: str
    duration: float
    visual_cue: str
    concepts: List[str]

class Script(BaseModel):
    script_id: str
    title: str
    total_duration: float
    word_count: int
    sections: List[Section]
    full_text: str
    created_at: datetime

class Transition(BaseModel):
    type: TransitionType
    duration: float
    direction: Optional[str] = None  # for slide transitions

class Shot(BaseModel):
    shot_id: str
    sequence: int
    visual_prompt: str
    audio_text: str
    duration: float
    shot_type: ShotType
    camera: str
    transition: Transition
    style_tags: List[str]

class Storyboard(BaseModel):
    storyboard_id: str
    script_id: str
    total_shots: int
    shots: List[Shot]
    total_duration: float
    metadata: Dict[str, Any]
    created_at: datetime

class VideoConfig(BaseModel):
    aspect_ratio: str = "16:9"
    resolution: str = "1080p"
    fps: int = 30
    style: str = "educational"
    voice: str = "zhixiaobai"
    background_music: Optional[str] = None

class GenerationRequest(BaseModel):
    request_id: str
    concept: str
    requirements: Dict[str, Any]
    video_config: VideoConfig
    created_at: datetime

class GenerationResult(BaseModel):
    request_id: str
    status: WorkflowState
    output_path: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any]
```

## 5. API集成方案

### 5.1 阿里百炼LLM集成

```python
import dashscope
from dashscope import Generation

class BailianLLMClient:
    def __init__(self, api_key: str):
        dashscope.api_key = api_key
        self.model = "qwen-max"

    def generate(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.7,
        response_format: str = "text"
    ) -> str:
        """
        调用百炼LLM生成内容

        Args:
            prompt: 输入提示词
            max_tokens: 最大token数
            temperature: 温度参数
            response_format: 返回格式（text/json）

        Returns:
            生成的内容
        """
        response = Generation.call(
            model=self.model,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            result_format=response_format
        )

        if response.status_code == 200:
            return response.output.text
        else:
            raise APIError(f"LLM API失败: {response.message}")
```

### 5.2 百炼视频生成API集成

```python
import requests
import asyncio

class BailianVideoClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://dashscope.aliyuncs.com/api/v1"

    async def generate_video(
        self,
        prompt: str,
        duration: float = 5.0,
        aspect_ratio: str = "16:9"
    ) -> Dict[str, Any]:
        """
        异步生成视频

        返回任务信息，需要轮询获取结果
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "lusheo-v1",  # 假设的模型名
            "input": {
                "prompt": prompt,
                "duration": duration,
                "aspect_ratio": aspect_ratio
            }
        }

        response = requests.post(
            f"{self.base_url}/videos/generations",
            headers=headers,
            json=payload
        )

        return response.json()

    async def get_task_status(
        self,
        task_id: str
    ) -> Dict[str, Any]:
        """查询任务状态"""
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }

        response = requests.get(
            f"{self.base_url}/tasks/{task_id}",
            headers=headers
        )

        return response.json()

    async def wait_for_completion(
        self,
        task_id: str,
        timeout: int = 600,
        poll_interval: int = 10
    ) -> str:
        """
        等待任务完成并返回视频URL

        Args:
            task_id: 任务ID
            timeout: 超时时间（秒）
            poll_interval: 轮询间隔（秒）

        Returns:
            视频下载URL
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            status = await self.get_task_status(task_id)

            if status["status"] == "succeeded":
                return status["output"]["video_url"]
            elif status["status"] == "failed":
                raise VideoGenerationError(status["error"])

            await asyncio.sleep(poll_interval)

        raise TimeoutError(f"任务超时: {task_id}")
```

### 5.3 TTS音频生成集成

```python
class BailianTTSClient:
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def text_to_speech(
        self,
        text: str,
        voice: str = "zhixiaobai",
        rate: float = 1.0,
        output_path: str = None
    ) -> str:
        """
        文本转语音

        Args:
            text: 输入文本
            voice: 音色
            rate: 语速
            output_path: 输出文件路径

        Returns:
            音频文件路径
        """
        # 使用阿里云TTS或百炼TTS API
        # 这里需要根据实际API文档实现

        pass
```

## 6. 错误处理与容错设计

### 6.1 错误分类

```python
class VidraftError(Exception):
    """基础错误类"""
    pass

class APIError(VidraftError):
    """API调用错误"""
    pass

class VideoGenerationError(VidraftError):
    """视频生成错误"""
    pass

class ScriptGenerationError(VidraftError):
    """脚本生成错误"""
    pass

class AssemblyError(VidraftError):
    """视频组装错误"""
    pass

class ConfigurationError(VidraftError):
    """配置错误"""
    pass
```

### 6.2 重试机制

```python
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    retry=retry_if_exception_type((APIError, TimeoutError))
)
async def generate_video_with_retry(
    client: BailianVideoClient,
    prompt: str,
    duration: float
) -> str:
    """带重试的视频生成"""
    return await client.generate_video(prompt, duration)
```

### 6.3 部分失败恢复

```python
class RecoveryManager:
    """失败恢复管理器"""

    async def recover_from_failure(
        self,
        failed_shot: Shot,
        cache: CacheManager
    ) -> str:
        """
        从失败中恢复

        策略：
        1. 检查缓存
        2. 降级方案（图片+转场）
        3. 重新生成
        """
        # 检查缓存
        cached = cache.get(failed_shot.shot_id)
        if cached:
            return cached

        # 尝试降级方案
        if self.can_degrade(failed_shot):
            return await self.degrade_to_image(failed_shot)

        # 重新生成
        return await self.regenerate(failed_shot)
```

## 7. 性能优化策略

### 7.1 并发生成

```python
import asyncio
from asyncio import Semaphore

class ConcurrencyManager:
    """并发控制"""

    def __init__(self, max_concurrent: int = 3):
        self.semaphore = Semaphore(max_concurrent)

    async def generate_videos_parallel(
        self,
        shots: List[Shot],
        client: VideoGeneratorClient
    ) -> List[str]:
        """并发生成视频片段"""
        tasks = []

        for shot in shots:
            async with self.semaphore:
                task = asyncio.create_task(
                    client.generate_video(
                        shot.visual_prompt,
                        shot.duration
                    )
                )
                tasks.append(task)

        return await asyncio.gather(*tasks)
```

### 7.2 缓存策略

```python
class CacheManager:
    """缓存管理器"""

    def __init__(self, cache_dir: str = "./cache"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def get_cache_key(self, content: str) -> str:
        """生成缓存键"""
        return hashlib.md5(content.encode()).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        cache_file = Path(self.cache_dir) / f"{key}.json"
        if cache_file.exists():
            with open(cache_file) as f:
                return json.load(f)
        return None

    def set(self, key: str, value: Any):
        """设置缓存"""
        cache_file = Path(self.cache_dir) / f"{key}.json"
        with open(cache_file, 'w') as f:
            json.dump(value, f)
```

### 7.3 流式处理

```python
class StreamProcessor:
    """流式处理器"""

    async def process_stream(
        self,
        storyboard: Storyboard,
        on_shot_completed: Callable
    ):
        """
        流式处理分镜头

        每生成一个镜头就立即回调，而不是等待全部完成
        """
        for i, shot in enumerate(storyboard.shots):
            video_url = await self.generate_single_shot(shot)
            await on_shot_completed(i, shot, video_url)
```

## 8. CLI交互设计（抖音版）

### 8.1 命令结构

```bash
# 主命令
vidraft [OPTIONS] COMMAND [ARGS]...

# 可用命令
  generate      生成抖音视频（核心命令）
  interactive   交互式模式
  script        仅生成文案
  render        从已有文案生成视频
  config        配置管理
  cache         缓存管理
  status        查看任务状态
  douyin        抖音专用功能（话题推荐、封面生成等）
```

### 8.2 核心命令设计（抖音版）

#### generate命令
```bash
vidraft generate [OPTIONS] CONCEPT

选项：
  --duration INTEGER       视频时长（秒）[默认: 60, 可选: 15/30/60]
  --style TEXT            风格 [douyin_viral|educational|animation]
  --audience TEXT         目标受众
  --output PATH           输出文件路径
  --keep-intermediate     保留中间文件
  --no-cache             禁用缓存
  --config PATH           配置文件路径
  --platform TEXT         目标平台 [默认: douyin]

示例：
  # 生成60秒抖音视频
  vidraft generate "认知失调理论" --duration 60 --output douyin.mp4

  # 生成15秒极速版
  vidraft generate "社会认同原理" --duration 15 --style douyin_viral
```

#### interactive命令（抖音版）
```bash
vidraft interactive

进入交互式模式，通过问答形式收集需求：

? 请输入要生成的学科概念：认知失调理论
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
```

#### douyin命令（新增）
```bash
# 生成抖音话题标签
vidraft douyin tags "认知失调理论"
# 输出：#心理学 #认知科学 #自我提升 #干货分享 #科普

# 生成抖音封面文字
vidraft douyin cover "认知失调理论"
# 输出：
# 主标题：为什么你死活不肯认错？
# 副标题：认知失调揭秘

# 分析抖音热门话题
vidraft douyin trending --category psychology
```

### 8.3 进度显示设计（抖音版）

```python
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.panel import Panel

console = Console()

def show_douyin_progress():
    """显示抖音视频生成进度"""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console
    ) as progress:
        # 阶段1：需求分析
        task1 = progress.add_task("📊 分析抖音话题热度...", total=100)
        progress.update(task1, advance=100)

        # 阶段2：文案生成
        task2 = progress.add_task("✍️  生成爆款文案...", total=100)
        progress.update(task2, advance=100)

        # 阶段3：分镜头设计
        task3 = progress.add_task("🎬 设计抖音分镜（9:16）...", total=100)
        progress.update(task3, advance=100)

        # 阶段4：视频生成（带数量显示）
        task4 = progress.add_task("🎥 生成视频片段...", total=20)
        for i in range(20):
            progress.update(task4, advance=1)

        # 阶段5：音频生成
        task5 = progress.add_task("🔊 生成抖音配音...", total=100)
        progress.update(task5, advance=100)

        # 阶段6：视频组装
        task6 = progress.add_task("🎬 合成抖音视频（1080x1920）...", total=100)
        progress.update(task6, advance=100)

    # 最终输出
    console.print(Panel.fit(
        "✅ 抖音视频生成完成！\n\n"
        "📹 规格: 1080x1920 (9:16) 30fps\n"
        "⏱️  时长: 60秒\n"
        "🎬 镜头: 20个\n"
        "💾 输出: douyin_output.mp4\n\n"
        "📝 建议标题: 为什么你死活不肯认错？\n"
        "🏷️  推荐话题: #心理学 #认知科学 #自我提升",
        title="🎉 抖音视频已就绪",
        border_style="bright_green"
    ))
```

## 9. 配置管理

### 9.1 配置文件结构 (config.yaml)

```yaml
# 百炼平台配置
bailian:
  api_key: "${BAILIAN_API_KEY}"  # 支持环境变量
  llm:
    model: "qwen-max"
    temperature: 0.7
    max_tokens: 2000
  video:
    model: "lusheo-v1"
    max_concurrent: 3
    timeout: 600
  audio:
    model: "sambert-zhichu-v1"
    default_voice: "zhixiaobai"

# 视频默认配置
video:
  aspect_ratio: "16:9"
  resolution: "1080p"
  fps: 30
  style: "educational"
  default_duration: 180

# 输出配置
output:
  base_dir: "./outputs"
  keep_intermediate: false
  format: "mp4"
  video_codec: "libx264"
  audio_codec: "aac"

# 缓存配置
cache:
  enabled: true
  dir: "./cache"
  max_size_gb: 10
  ttl_days: 7

# 日志配置
logging:
  level: "INFO"
  file: "./vidraft.log"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# 性能配置
performance:
  max_concurrent_requests: 3
  chunk_size: 5
  enable_streaming: true

# 错误处理配置
error_handling:
  max_retries: 3
  retry_delay: 2
  fallback_to_image: true
```

### 9.2 环境变量支持

```bash
# .env 文件
BAILIAN_API_KEY=sk-xxxxx
VIDRAFT_OUTPUT_DIR=/path/to/outputs
VIDRAFT_CACHE_ENABLED=true
VIDRAFT_LOG_LEVEL=DEBUG
```

## 10. 测试策略

### 10.1 单元测试

```python
import pytest
from src.core.analyzer import DemandAnalyzer

class TestDemandAnalyzer:
    def test_extract_concepts(self):
        analyzer = DemandAnalyzer()
        result = analyzer.analyze("认知失调理论")
        assert "concepts" in result
        assert len(result["concepts"]) > 0

    def test_invalid_input(self):
        analyzer = DemandAnalyzer()
        with pytest.raises(ValueError):
            analyzer.analyze("")
```

### 10.2 集成测试

```python
class TestWorkflowIntegration:
    @pytest.mark.asyncio
    async def test_end_to_end_generation(self):
        orchestrator = WorkflowOrchestrator()
        result = await orchestrator.generate(
            concept="测试概念",
            duration=30
        )
        assert result.status == WorkflowState.COMPLETED
        assert Path(result.output_path).exists()
```

### 10.3 Mock测试

```python
from unittest.mock import Mock, patch

class TestVideoGenerator:
    @patch('src.generators.video_client.requests.post')
    async def test_generate_video(self, mock_post):
        mock_post.return_value.json.return_value = {
            "task_id": "test_123",
            "status": "processing"
        }

        client = BailianVideoClient("test_key")
        result = await client.generate_video("test prompt")
        assert result["task_id"] == "test_123"
```

## 11. 部署与发布

### 11.1 打包配置 (pyproject.toml)

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "vidraft"
version = "0.1.0"
description = "AI视频生成工作流工具"
authors = [{name = "Your Name"}]
license = {text = "MIT"}
requires-python = ">=3.10"
dependencies = [
    "click>=8.1.0",
    "pydantic>=2.0.0",
    "dashscope>=1.0.0",
    "ffmpeg-python>=0.2.0",
    "rich>=13.0.0",
    "pyyaml>=6.0",
    "tenacity>=8.2.0",
    "aiohttp>=3.8.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0",
    "black>=23.0.0",
    "mypy>=1.0.0",
]

[project.scripts]
vidraft = "src.main:cli"

[tool.black]
line-length = 88
target-version = ['py310']

[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
```

### 11.2 安装方式

```bash
# 从源码安装
git clone https://github.com/yourname/vidraft.git
cd vidraft
pip install -e .

# 使用pip安装
pip install vidraft

# 配置API密钥
vidraft config set api_key your_api_key
```

## 12. 后续扩展方向

### 12.1 功能扩展
- [ ] Web界面
- [ ] 批量生成模式
- [ ] 视频模板系统
- [ ] 自定义风格训练
- [ ] 多语言支持
- [ ] 视频编辑功能（裁剪、重新排序）

### 12.2 质量优化
- [ ] A/B测试不同Prompt
- [ ] 用户反馈收集
- [ ] 自动质量评估
- [ ] Prompt自动优化

### 12.3 平台扩展
- [ ] 支持其他视频生成API
- [ ] 本地模型支持（降低成本）
- [ ] 分布式渲染集群

---

## 附录A: 术语表

| 术语 | 定义 |
|-----|------|
| Shot | 镜头，视频的基本组成单元 |
| Storyboard | 分镜头脚本 |
| Prompt | 提示词，给AI的输入描述 |
| LLM | Large Language Model，大语言模型 |
| TTS | Text-to-Speech，文本转语音 |
| FFmpeg | 音视频处理工具 |

## 附录B: 参考资料

- [阿里百炼平台文档](https://help.aliyun.com/zh/dashscope/)
- [FFmpeg官方文档](https://ffmpeg.org/documentation.html)
- [Click CLI框架](https://click.palletsprojects.com/)
- [Rich终端美化](https://rich.readthedocs.io/)
