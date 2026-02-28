# 万相2.6 i2v API 常见问题排查指南

## 1. HTTP 400 错误 - 参数错误

### 错误示例
```json
{
    "code": "InvalidParameter",
    "message": "duration is invalid"
}
```

### 原因和解决

| 错误信息 | 原因 | 解决方案 |
|---------|------|---------|
| `duration is invalid` | duration不在2-15范围内 | 使用整数：2, 3, 4, ..., 15 |
| `resolution is invalid` | resolution值错误 | 使用：480P, 720P, 1080P |
| `prompt is too long` | prompt超过2100字符 | 缩短prompt，移除冗余描述 |
| `img_url is required` | 缺少首帧图 | 必须提供img_url（图生视频） |
| `invalid image url` | img_url无效 | 确保URL公网可访问，格式正确 |

### 代码示例
```python
# ✅ 正确
config = VideoGenerationConfig(
    duration=5,           # 整数，2-15
    resolution="720P",    # 大小写正确
)

# ❌ 错误
config = VideoGenerationConfig(
    duration=5.5,         # 不能是小数
    resolution="720p",    # 大小写错误
)
```

## 2. HTTP 401 错误 - 认证失败

### 错误示例
```json
{
    "code": "AuthFailed",
    "message": "Invalid API key"
}
```

### 原因和解决
1. **API Key错误**：检查 `DASHSCOPE_API_KEY` 环境变量
2. **API Key格式**：确保格式为 `sk-xxxxxxxx`
3. **地域不匹配**：
   - 北京地域：`https://dashscope.aliyuncs.com`
   - 新加坡地域：`https://dashscope-intl.aliyuncs.com`
   - 美国地域：`https://dashscope-us.aliyuncs.com`

### 解决方案
```bash
# 检查API Key
echo $DASHSCOPE_API_KEY

# 设置API Key（正确格式）
export DASHSCOPE_API_KEY="sk-xxxxxxxxxxxxxxxx"

# 测试API Key
curl -H "Authorization: Bearer $DASHSCOPE_API_KEY" \
  https://dashscope.aliyuncs.com/api/v1/tasks/test
```

## 3. HTTP 429 错误 - 限流

### 错误示例
```json
{
    "code": "RateLimitExceeded",
    "message": "Too many requests"
}
```

### 解决方案
```python
import time
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
def generate_video_with_retry(client, prompt, img_url):
    try:
        return client.generate_video(prompt, img_url)
    except requests.HTTPError as e:
        if e.response.status_code == 429:
            wait_time = int(e.response.headers.get("Retry-After", 15))
            print(f"⏳ 限流，等待 {wait_time} 秒...")
            time.sleep(wait_time)
        raise
```

## 4. 任务超时 - TIMEOUT

### 问题表现
```python
TimeoutError: 任务超时: xxx, 已等待 600 秒
```

### 原因和解决

| 原因 | 解决方案 |
|------|---------|
| 队列繁忙 | 延长max_wait_time到900秒（15分钟） |
| duration过长 | 减小duration（2-5秒更快） |
| resolution过高 | 使用720P而非1080P |
| shot_type=multi | 改为single更快 |

### 优化建议
```python
# 快速生成配置（适合测试）
quick_config = VideoGenerationConfig(
    model="wan2.6-i2v-flash",  # flash版本更快
    resolution="720P",         # 降低分辨率
    duration=3,                # 缩短时长
    shot_type="single"         # 单镜头模式
)

# 高质量配置（用于最终视频）
quality_config = VideoGenerationConfig(
    model="wan2.6-i2v",
    resolution="1080P",
    duration=5,
    shot_type="multi"
)
```

## 5. URL不可访问

### 错误示例
```json
{
    "code": "InvalidImageUrl",
    "message": "Failed to download image"
}
```

### 原因和解决
1. **URL不是公网可访问**：
   - 本地文件 ❌
   - 内网URL ❌
   - 需要认证的URL ❌
   - 公网CDN URL ✅

2. **解决方案**：
```python
# ❌ 错误
img_url = "file:///path/to/image.jpg"
img_url = "http://localhost:8000/image.jpg"

# ✅ 正确
img_url = "https://example.com/public/image.jpg"
img_url = "https://oss-cn-hangzhou.aliyuncs.com/bucket/image.jpg"

# 上传到OSS并获取公网URL
from oss2 import Auth
import oss2

auth = Auth('your-access-key-id', 'your-access-key-secret')
bucket = oss2.Bucket(auth, 'https://oss-cn-hangzhou.aliyuncs.com', 'your-bucket')

bucket.put_object_from_file('image.jpg', 'local/image.jpg')
img_url = bucket.sign_url('GET', 'image.jpg', 3600)  # 1小时有效
```

## 6. 任务状态UNKNOWN

### 问题表现
```python
result.status == "UNKNOWN"  # task_id不存在或已过期
```

### 原因和解决
1. **task_id有效期24小时**：超过24小时无法查询
2. **错误的task_id**：检查task_id格式

### 解决方案
```python
# 保存task_id和时间戳
task_info = {
    "task_id": task_id,
    "created_at": time.time(),
    "expires_at": time.time() + 24 * 3600  # 24小时后过期
}

# 查询前检查
if time.time() > task_info["expires_at"]:
    print("⚠️ task_id已过期，需要重新创建任务")
else:
    result = client.get_task_status(task_info["task_id"])
```

## 7. 视频URL下载失败

### 问题
```python
video_url有效期为24小时，需要及时下载
```

### 解决方案
```python
import requests
from pathlib import Path

def download_video(video_url: str, output_path: str):
    """下载视频到本地"""
    response = requests.get(video_url, stream=True)
    response.raise_for_status()

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    print(f"✅ 视频已保存: {output_path}")

# 使用示例
final_result = client.wait_for_completion(task_id)
if final_result.video_url:
    download_video(
        final_result.video_url,
        f"outputs/clips/{task_id}.mp4"
    )
```

## 8. 抖音9:16竖屏配置

### 关键点
```python
# 抖音竖屏Prompt模板
DOUYIN_PROMPT_TEMPLATE = """
竖屏9:16构图，{content}
要求：
- 主体居中，上下留白放字幕
- 高对比度，视觉冲击力强
- 抖音风格，快节奏
- 明亮清晰，细节丰富
"""

# 使用示例
prompt = DOUYIN_PROMPT_TEMPLATE.format(
    content="人物困惑表情特写，眼神疑惑"
)

# 配置
config = VideoGenerationConfig(
    resolution="720P",  # 或1080P
    duration=3,         # 抖音2-5秒
    prompt_extend=True  # 让AI自动优化为竖屏
)
```

## 9. 调试技巧

### 打印完整请求和响应
```python
import logging

# 开启调试日志
logging.basicConfig(level=logging.DEBUG)
logging.getLogger("requests").setLevel(logging.DEBUG)
logging.getLogger("urllib3").setLevel(logging.DEBUG)

# 或者手动打印
print("=== 请求 ===")
print(f"URL: {url}")
print(f"Headers: {headers}")
print(f"Payload: {json.dumps(payload, indent=2, ensure_ascii=False)}")

print("\n=== 响应 ===")
print(f"Status: {response.status_code}")
print(f"Body: {response.text}")
```

### 使用Postman测试
```bash
# 导出curl命令
curl --location 'https://dashscope.aliyuncs.com/api/v1/services/aigc/video-generation/video-synthesis' \
  -H 'X-DashScope-Async: enable' \
  -H "Authorization: Bearer $DASHSCOPE_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "wan2.6-i2v-flash",
    "input": {
        "prompt": "竖屏构图，人物特写",
        "img_url": "https://example.com/image.jpg"
    },
    "parameters": {
        "resolution": "720P",
        "duration": 3,
        "prompt_extend": true,
        "shot_type": "single"
    }
}'
```

## 10. 最佳实践

### 1. 并发控制
```python
import asyncio
from asyncio import Semaphore

semaphore = Semaphore(5)  # 最多5个并发任务

async def generate_with_limit(client, prompt, img_url):
    async with semaphore:
        return await client.generate_video(prompt, img_url)

# 批量生成
tasks = [
    generate_with_limit(client, prompt, img_url)
    for prompt, img_url in zip(prompts, img_urls)
]
results = await asyncio.gather(*tasks)
```

### 2. 缓存机制
```python
import hashlib
import json
from pathlib import Path

def get_cache_key(prompt: str, config: VideoGenerationConfig) -> str:
    """生成缓存键"""
    content = f"{prompt}_{config.resolution}_{config.duration}"
    return hashlib.md5(content.encode()).hexdigest()

def save_cache(task_id: str, result: dict, cache_dir: str = "./cache"):
    """保存缓存"""
    Path(cache_dir).mkdir(exist_ok=True)
    cache_file = Path(cache_dir) / f"{task_id}.json"

    with open(cache_file, 'w') as f:
        json.dump(result, f, indent=2)

def load_cache(task_id: str, cache_dir: str = "./cache") -> dict:
    """加载缓存"""
    cache_file = Path(cache_dir) / f"{task_id}.json"
    if cache_file.exists():
        with open(cache_file) as f:
            return json.load(f)
    return None
```

### 3. 错误重试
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
    retry=retry_if_exception_type(requests.HTTPError)
)
def generate_video_with_retry(client, prompt, img_url, config):
    """带重试的视频生成"""
    return client.generate_video(prompt, img_url, config)
```

## 快速检查清单

生成视频前，确认：

- [ ] API Key已设置且格式正确
- [ ] img_url是公网可访问的URL
- [ ] duration是整数且在2-15之间
- [ ] resolution是480P/720P/1080P
- [ ] prompt不为空且不超过2100字符
- [ ] 设置了`X-DashScope-Async: enable` header
- [ ] 使用正确的endpoint（北京/新加坡/美国）
- [ ] 实现了轮询机制（check_interval=15秒）
- [ ] 设置了合理的max_wait_time（600-900秒）
- [ ] 准备下载视频URL（24小时有效）

## 联系支持

如果以上方法都无法解决问题：
1. 查看官方文档：https://help.aliyun.com/zh/model-studio/
2. 提交工单：阿里云控制台 -> 工单系统
3. 费用咨询：https://www.alibabacloud.com/zh/product/model-studio/pricing
