# 迁移指南：从阿里百炼切换到火山方舟API

## 概述

本文档介绍如何将 vidraft 项目从阿里百炼平台迁移到字节跳动火山方舟平台。

## 为什么迁移到火山方舟？

### 优势对比

| 特性 | 阿里百炼 | 火山方舟 |
|------|---------|---------|
| **视频时长** | 2-5秒 | **2-12秒** |
| **音画同步** | 不支持 | **支持（1.5 Pro模型）** |
| **图像质量** | 良好 | **更优** |
| **生成速度** | 标准速度 | **快速模式可选** |
| **并发控制** | 5并发 | **5并发** |
| **价格** | 按量计费 | **更具竞争力** |

## 迁移步骤

### 步骤1: 获取火山方舟API密钥

1. 访问 [火山方舟控制台](https://console.volcengine.com/ark)
2. 注册/登录账号
3. 创建API密钥
4. 记录密钥（格式：`ark-xxxxxxxx`）

### 步骤2: 更新环境变量

编辑 `.env` 文件：

```bash
# 火山方舟API密钥
ARK_API_KEY=your_volcengine_api_key_here

# API提供商选择
API_PROVIDER=volcengine
```

或使用命令行：

```bash
export ARK_API_KEY="your_volcengine_api_key"
export API_PROVIDER="volcengine"
```

### 步骤3: 更新配置文件

编辑 `config.yaml`：

```yaml
# 火山方舟配置
volcengine:
  api_key: "${ARK_API_KEY}"
  video_model: "doubao-seedance-1-5-pro-251215"
  image_model: "doubao-seedream-4-5-251128"
  base_url: "https://operator.las.cn-beijing.volces.com/api/v1"
  max_concurrent: 5
  timeout: 600
  watermark: false

# API提供商选择
api_provider: "volcengine"
```

### 步骤4: 清理旧缓存（可选）

切换API提供商后，建议清理缓存以避免冲突：

```bash
# 清理视频缓存
rm -rf ./cache/clips/*

# 清理图像缓存
rm -rf ./cache/images/*

# 清理所有缓存
rm -rf ./cache/*
```

### 步骤5: 验证迁移

运行测试命令验证配置：

```bash
# 测试视频生成
python -m pytest tests/test_video_client.py -v

# 测试图像生成
python -m pytest tests/test_image_client.py -v

# 生成测试视频
vidraft generate "认知失调理论" --duration 30
```

## API对比

### 视频生成

#### 阿里百炼格式

**请求**:
```json
{
  "model": "wan2.6-i2v-flash",
  "input": {
    "prompt": "画面描述",
    "img_url": "https://..."
  },
  "parameters": {
    "resolution": "720P",
    "duration": 5
  }
}
```

**响应**:
```json
{
  "output": {
    "task_id": "xxx",
    "task_status": "SUCCEEDED",
    "video_url": "https://..."
  }
}
```

#### 火山方舟格式

**请求**:
```json
{
  "model": "doubao-seedance-1-5-pro-251215",
  "content": [
    {"type": "text", "text": "画面描述"},
    {"type": "image_url", "image_url": {"url": "https://..."}}
  ],
  "ratio": "9:16",
  "duration": 5,
  "resolution": "720p",
  "watermark": false
}
```

**响应**:
```json
{
  "data": {
    "task_id": "xxx",
    "status": "succeeded",
    "results": [{"url": "https://..."}]
  }
}
```

### 图像生成

#### 阿里百炼格式

**请求**:
```json
{
  "model": "wan2.6-t2i",
  "input": {
    "messages": [{
      "role": "user",
      "content": [{"text": "画面描述"}]
    }]
  },
  "parameters": {
    "size": "768*1360"
  }
}
```

**响应**:
```json
{
  "output": {
    "choices": [{
      "message": {
        "content": [{"image": "https://..."}]
      }
    }]
  }
}
```

#### 火山方舟格式

**请求**:
```json
{
  "model": "doubao-seedream-4-5-251128",
  "prompt": "画面描述",
  "size": "2K",
  "response_format": "url",
  "watermark": false
}
```

**响应**:
```json
{
  "data": {
    "data": [{"url": "https://..."}]
  }
}
```

## 代码差异

### 配置类

**之前（只支持百炼）**:
```python
class Settings(BaseModel):
    bailian: BailianConfig
```

**之后（支持双提供商）**:
```python
class Settings(BaseModel):
    bailian: BailianConfig
    volcengine: VolcengineConfig
    api_provider: str = "volcengine"
```

### 客户端初始化

**之前**:
```python
def __init__(self):
    settings = get_settings()
    api_key = settings.bailian.api_key
    base_url = "https://dashscope.aliyuncs.com/..."
    self.model = settings.bailian.video_model
```

**之后**:
```python
def __init__(self):
    settings = get_settings()
    self.api_provider = settings.api_provider

    if self.api_provider == "volcengine":
        api_key = settings.volcengine.api_key
        base_url = settings.volcengine.base_url
        self.model = settings.volcengine.video_model
        self.watermark = settings.volcengine.watermark
    else:
        api_key = settings.bailian.api_key
        base_url = settings.bailian.video_base_url
        self.model = settings.bailian.video_model
        self.watermark = False
```

## 常见问题

### Q1: 切换后缓存失效怎么办？

A: 这是正常现象。不同API提供商的缓存键包含provider标识，切换后需要重新生成。

### Q2: 如何临时回滚到百炼？

A: 修改环境变量或配置文件：
```bash
export API_PROVIDER=bailian
```

### Q3: 火山方舟的模型如何选择？

A:
- **视频**: `doubao-seedance-1-5-pro-251215`（推荐，支持音画同步）
- **图像**: `doubao-seedream-4-5-251128`（高质量）

### Q4: 水印如何设置？

A: 在 `config.yaml` 中设置：
```yaml
volcengine:
  watermark: false  # 设置为true启用水印
```

### Q5: 视频时长参数有变化吗？

A: 有变化：
- 百炼：2-5秒
- 火山方舟：2-12秒（建议保持3-5秒以匹配快节奏风格）

### Q6: 并发数有变化吗？

A: 两个平台都支持5并发，无需调整。

## 性能优化建议

### 使用火山方舟的优势

1. **更长视频**: 可以生成8-12秒的长镜头，减少转场次数
2. **音画同步**: 使用1.5 Pro模型可以同时生成音频和视频
3. **更高质量**: 图像细节更丰富，适合科普类内容

### 批量生成优化

```python
# 充分利用5并发
client = VideoGeneratorClient(max_concurrent=5)
results = await client.generate_from_shots(shots, progress)
```

## 故障排查

### 问题1: API认证失败

**症状**: `401 Unauthorized` 错误

**解决方案**:
1. 检查API密钥格式是否正确
2. 确认 `api_provider` 设置正确
3. 验证环境变量是否生效

### 问题2: 任务超时

**症状**: `TimeoutError` 错误

**解决方案**:
1. 增加timeout配置（默认600秒）
2. 检查网络连接
3. 减少并发数

### 问题3: 响应解析失败

**症状**: `响应格式异常` 错误

**解决方案**:
1. 确认API提供商配置正确
2. 检查响应格式是否与预期一致
3. 查看日志文件 `vidraft.log`

## 参考资源

- [火山方舟官方文档](https://www.volcengine.com/docs/84313)
- [火山方舟API参考](https://www.volcengine.com/docs/84313/1253228)
- [阿里百炼API文档](https://help.aliyun.com/zh/dashscope/)
- [项目问题反馈](https://github.com/yourname/vidraft/issues)

## 更新日志

### v0.2.0 (2025-02-26)
- ✅ 新增火山方舟API支持
- ✅ 支持双API提供商切换
- ✅ 更新配置系统
- ✅ 更新测试用例
- ✅ 完善文档

---

如有问题，请提交 [Issue](https://github.com/yourname/vidraft/issues) 或查阅 [主文档](../README.md)。
