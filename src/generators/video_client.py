"""Video generation client for Bailian Wanxiang and Volcengine Ark APIs."""

import asyncio
import hashlib
import json
import logging
from pathlib import Path
from typing import Any, Optional

import aiohttp
from rich.progress import Progress

from src.config import get_settings
from src.generators.base_client import (
    APIError,
    BaseAPIClient,
    RateLimitError,
    TaskFailedError,
    TimeoutError as APITimeoutError,
)
from src.generators.llm_client import UnifiedLLMClient, LLMError

logger = logging.getLogger(__name__)


class VideoGenerationResult:
    """视频生成结果."""

    def __init__(
        self,
        task_id: str,
        status: str,
        video_url: Optional[str] = None,
        error: Optional[str] = None,
        metadata: Optional[dict] = None,
    ):
        self.task_id = task_id
        self.status = status
        self.video_url = video_url
        self.error = error
        self.metadata = metadata or {}

    def is_successful(self) -> bool:
        """是否成功."""
        return self.status == "succeeded" and self.video_url is not None


class VideoGeneratorClient(BaseAPIClient):
    """视频生成客户端 - 支持百炼和火山方舟API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        max_concurrent: Optional[int] = None,
        cache_enabled: bool = True,
        sequential_mode: bool = False,
        delay_between_requests: float = 2.0,
    ):
        """初始化视频生成客户端.

        Args:
            api_key: API密钥，默认从配置读取
            max_concurrent: 最大并发数，默认从配置读取
            cache_enabled: 是否启用缓存
            sequential_mode: 是否使用顺序生成模式（避免API限流）
            delay_between_requests: 顺序模式下请求之间的延迟（秒）
        """
        settings = get_settings()

        # 根据配置选择API提供商
        self.api_provider = getattr(settings, 'api_provider', 'volcengine')

        if self.api_provider == "volcengine":
            api_key = api_key or settings.volcengine.api_key
            max_concurrent = max_concurrent or settings.volcengine.max_concurrent
            base_url = "https://ark.cn-beijing.volces.com/api/v3"  # 火山方舟LLM API端点
            timeout = settings.volcengine.timeout
            self.model = settings.volcengine.video_model
            self.watermark = settings.volcengine.watermark
        else:  # bailian
            api_key = api_key or settings.bailian.api_key
            max_concurrent = max_concurrent or settings.bailian.max_concurrent
            base_url = settings.bailian.video_base_url
            timeout = settings.bailian.timeout
            self.model = settings.bailian.video_model
            self.watermark = False  # 百炼不支持此参数

        super().__init__(
            api_key=api_key,
            base_url=base_url,
            max_concurrent=max_concurrent,
            timeout=timeout,
            sequential_mode=sequential_mode,
            delay_between_requests=delay_between_requests,
        )

        self.cache_enabled = cache_enabled
        self.cache_dir = Path(settings.cache.clips_dir)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        # 初始化LLM客户端（用于优化提示词）
        self.llm_client = UnifiedLLMClient(api_key=api_key)
        self.optimize_prompts = True  # 是否启用LLM优化提示词

    def _create_failed_result(self, error: Exception) -> VideoGenerationResult:
        """创建失败的音频生成结果.

        Args:
            error: 异常对象

        Returns:
            失败的VideoGenerationResult对象
        """
        return VideoGenerationResult(
            task_id="",
            status="failed",
            video_url=None,
            error=str(error),
        )

    async def _optimize_prompt_for_seedance(
        self,
        visual_prompt: str,
        audio_text: Optional[str] = None,
        duration: float = 3.0,
    ) -> str:
        """使用LLM优化提示词为Seedance 1.5友好格式.

        Args:
            visual_prompt: 视频画面描述
            audio_text: 旁白文本（画外音）
            duration: 视频时长

        Returns:
            优化后的提示词
        """
        if not self.optimize_prompts:
            # 如果未启用优化，直接返回简单组合
            if audio_text:
                return f"{visual_prompt}\n[画外音解说/人物静音]: {audio_text}"
            return visual_prompt

        try:
            # 构建优化提示词
            optimization_prompt = f"""你是一个专业的视频生成提示词优化专家，擅长为Seedance 1.5视频生成模型优化提示词。

请根据以下信息，生成一个Seedance 1.5友好的视频生成提示词：

## 原始画面描述
{visual_prompt}

## 旁白文本（画外音）
{audio_text if audio_text else "无"}

## 视频参数
- 时长: {duration}秒
- 人物状态: 静音/不说话
- 音频类型: 画外音解说

## 优化要求

1. **画面描述优化**:
   - 保持原画面描述的核心视觉元素
   - 添加动态动词和动作描述
   - 强调人物表情和肢体动作（但不说话）
   - 使用Seedance友好的关键词

2. **旁白处理**:
   - 明确标识为画外音（Voiceover/Narration）
   - 强调人物静音（Character silent/mute）
   - 说明旁白与画面的同步关系

3. **Seedance关键词**:
   - 添加 "vertical video", "9:16 aspect ratio"
   - "smooth camera movement"
   - "consistent character"
   - "cinematic lighting"

## 输出格式

直接输出优化后的提示词（不要任何解释，只要提示词本身）：

```text
[优化后的提示词]
```

现在请优化这个提示词："""

            # 调用LLM优化
            logger.info("调用LLM优化视频生成提示词...")
            optimized = self.llm_client.call(optimization_prompt)
            logger.info(f"提示词优化完成，原长度: {len(visual_prompt)}, 新长度: {len(optimized)}")

            # 提取优化后的提示词（去除可能的markdown标记）
            optimized = optimized.strip()
            if optimized.startswith("```"):
                optimized = optimized.split("```")[1]
                if optimized.startswith("text"):
                    optimized = optimized[4:].strip()
            optimized = optimized.strip().split("```")[0].strip()

            return optimized

        except LLMError as e:
            logger.warning(f"LLM优化失败，使用原始提示词: {e}")
            # 降级到简单组合
            if audio_text:
                return f"{visual_prompt}\n[画外音解说/人物静音]: {audio_text}"
            return visual_prompt

    def _get_cache_key(self, prompt: str, duration: float, resolution: str, img_url: Optional[str] = None) -> str:
        """生成缓存键."""
        content = f"{self.api_provider}_{prompt}_{duration}_{resolution}"
        if img_url:
            content += f"_{img_url}"
        return hashlib.md5(content.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[dict[str, Any]]:
        """从缓存加载."""
        if not self.cache_enabled:
            return None

        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"缓存读取失败: {e}")
        return None

    def _save_to_cache(self, cache_key: str, result: dict[str, Any]) -> None:
        """保存到缓存."""
        if not self.cache_enabled:
            return

        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"缓存保存失败: {e}")

    async def generate(
        self,
        prompt: str,
        img_url: Optional[str] = None,
        audio_text: Optional[str] = None,
        duration: float = 3.0,
        resolution: str = "720P",
        aspect_ratio: str = "9:16",
        use_cache: bool = True,
    ) -> VideoGenerationResult:
        """生成视频片段.

        Args:
            prompt: 画面描述 (video_prompt - 动态动作描述)
            img_url: 首帧图像URL（可选，图生视频）
            audio_text: 旁白/音频文本（可选，用于音画同步）
            duration: 时长（秒），2-5秒
            resolution: 分辨率 (720P或1080P)
            aspect_ratio: 画面比例 (9:16或16:9)
            use_cache: 是否使用缓存

        Returns:
            视频生成结果
        """
        # 检查缓存
        if use_cache:
            cache_key = self._get_cache_key(prompt, duration, resolution, img_url)
            cached = self._load_from_cache(cache_key)
            if cached and cached.get("status") == "succeeded":
                logger.info("从缓存加载视频")
                return VideoGenerationResult(
                    task_id=cached["task_id"],
                    status=cached["status"],
                    video_url=cached.get("video_url"),
                    metadata=cached.get("metadata"),
                )

        logger.info(f"生成视频: provider={self.api_provider}, prompt长度={len(prompt)}, 时长={duration}秒, 音频={'有' if audio_text else '无'}")

        # 使用LLM优化提示词为Seedance友好格式
        optimized_prompt = await self._optimize_prompt_for_seedance(
            visual_prompt=prompt,
            audio_text=audio_text,
            duration=duration,
        )
        logger.info(f"提示词优化完成: {len(prompt)} -> {len(optimized_prompt)} 字符")

        # 根据API提供商构建不同的请求格式
        if self.api_provider == "volcengine":
            # 火山方舟格式 - 使用优化后的提示词
            content = [{"type": "text", "text": optimized_prompt}]
            if img_url:
                content.append({
                    "type": "image_url",
                    "image_url": {"url": img_url}
                })

            request_data = {
                "model": self.model,
                "content": content
            }
            # 火山方舟视频生成端点
            endpoint = "/contents/generations/tasks"
            headers = {}  # 使用默认headers
        else:
            # 百炼格式 - 使用优化后的提示词
            request_data = {
                "model": self.model,
                "input": {
                    "prompt": optimized_prompt,
                },
                "parameters": {
                    "resolution": resolution,
                    "duration": int(duration),
                    "prompt_extend": True,
                    "shot_type": "multi",
                },
            }
            if img_url:
                request_data["input"]["img_url"] = img_url
            endpoint = "/video-synthesis"
            headers = {"X-DashScope-Async": "enable"}

        # 打印实际发送的请求（调试用）
        print(f"\n=== 实际发送的请求 ===")
        print(f"API Provider: {self.api_provider}")
        print(f"URL: {self.base_url}{endpoint}")
        print(f"Request: {json.dumps(request_data, ensure_ascii=False, indent=2)}")
        print(f"=======================\n")

        try:
            # 提交任务（异步调用）
            headers = {**self._get_headers(), **headers}
            # 确保 Content-Type 是 UTF-8 编码的 JSON
            headers["Content-Type"] = "application/json; charset=utf-8"
            url = f"{self.base_url}{endpoint}"

            # 手动序列化 JSON，确保中文不被转义 (ensure_ascii=False)
            json_data = json.dumps(request_data, ensure_ascii=False)

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    data=json_data,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as response:
                    if response.status == 429:
                        raise RateLimitError("API rate limit exceeded")
                    elif response.status >= 400:
                        error_text = await response.text()
                        raise APIError(f"API error {response.status}: {error_text}")

                    response_data = await response.json()

            # 获取任务ID - 根据API提供商解析不同的响应格式
            task_id = None
            if self.api_provider == "volcengine":
                # 火山方舟格式: {"id": "cgt-xxxxxxxxx"}
                task_id = response_data.get("id")
            else:
                # 百炼格式: {"output": {"task_id": "..."}}
                task_id = response_data.get("output", {}).get("task_id")

            if not task_id:
                raise APIError(f"响应中没有task_id: {response_data}")

            logger.info(f"任务已提交: {task_id}")

            # 轮询任务状态
            result = await self._wait_for_completion(task_id)

            # 保存到缓存
            if use_cache and result.is_successful():
                cache_data = {
                    "provider": self.api_provider,
                    "task_id": result.task_id,
                    "status": result.status,
                    "video_url": result.video_url,
                    "metadata": result.metadata,
                }
                self._save_to_cache(cache_key, cache_data)

            return result

        except Exception as e:
            logger.error(f"视频生成失败: {e}")
            raise

    async def _wait_for_completion(
        self,
        task_id: str,
        poll_interval: int = 5,
        max_wait: int = 600,
    ) -> VideoGenerationResult:
        """等待任务完成.

        Args:
            task_id: 任务ID
            poll_interval: 轮询间隔（秒）
            max_wait: 最大等待时间（秒）

        Returns:
            视频生成结果
        """
        import time

        start_time = time.time()

        while time.time() - start_time < max_wait:
            try:
                status_data = await self._get_task_status(task_id)

                # 根据API提供商解析不同的状态格式
                if self.api_provider == "volcengine":
                    # 火山方舟格式: {"status": "succeeded|failed|...", "content": {"video_url": "..."}}
                    status = status_data.get("status", "UNKNOWN")
                else:
                    # 百炼格式: {"output": {"task_status": "PENDING|RUNNING|SUCCEEDED|FAILED", ...}}
                    status = status_data.get("output", {}).get("task_status", "UNKNOWN")

                # 打印完整响应便于调试
                logger.info(f"任务状态响应 [{task_id}]: provider={self.api_provider}, status={status}")

                logger.debug(f"任务状态: {task_id} -> {status}")

                # 统一状态码处理
                if status in ["SUCCEEDED", "succeeded"]:
                    # 任务成功 - 解析视频URL
                    video_url = None
                    if self.api_provider == "volcengine":
                        # 火山方舟: content.video_url
                        video_url = status_data.get("content", {}).get("video_url")
                    else:
                        # 百炼: output.video_url
                        video_url = status_data.get("output", {}).get("video_url")

                    return VideoGenerationResult(
                        task_id=task_id,
                        status="succeeded",
                        video_url=video_url,
                        metadata=status_data,
                    )

                elif status in ["FAILED", "failed"]:
                    # 任务失败，直接打印完整响应
                    print(f"\n=== 任务失败完整响应 ===\n{status_data}\n========================\n")
                    error_msg = "Unknown error"
                    if self.api_provider == "volcengine":
                        error_msg = status_data.get("error", "Unknown error")
                    else:
                        error_msg = status_data.get("output", {}).get("error", {}).get("message") or status_data.get("message") or error_msg
                    raise TaskFailedError(f"任务失败: {error_msg}")

                elif status in ["PENDING", "RUNNING", "QUEUED", "pending", "running", "queued", "PROCESSING", "processing"]:
                    # 继续等待
                    await asyncio.sleep(poll_interval)
                else:
                    logger.warning(f"未知状态: {status}")
                    await asyncio.sleep(poll_interval)

            except Exception as e:
                if isinstance(e, TaskFailedError):
                    raise
                logger.warning(f"查询状态失败: {e}")
                await asyncio.sleep(poll_interval)

        raise APITimeoutError(f"任务超时: {task_id}")

    async def _get_task_status(self, task_id: str) -> dict[str, Any]:
        """查询任务状态.

        Args:
            task_id: 任务ID

        Returns:
            任务状态数据
        """
        # 根据API提供商使用不同的查询端点
        if self.api_provider == "volcengine":
            # 火山方舟: GET /contents/generations/tasks/{task_id}
            status_url = f"{self.base_url}/contents/generations/tasks/{task_id}"
        else:
            # 百炼: GET /tasks/{task_id} (使用独立端点)
            status_url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"

        async with aiohttp.ClientSession() as session:
            async with session.get(
                status_url,
                headers=self._get_headers(),
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status >= 400:
                    error_text = await response.text()
                    raise APIError(f"查询状态失败 {response.status}: {error_text}")

                return await response.json()

    async def generate_from_shots(
        self,
        shots: list[dict[str, Any]],
        progress: Optional[Any] = None,
        task_id: Optional[str] = None,
        use_cache: bool = True,
    ) -> list[VideoGenerationResult]:
        """从镜头列表批量生成视频.

        Args:
            shots: 镜头列表，每个镜头包含 visual_prompt, img_url, audio_text, duration, resolution, aspect_ratio
            progress: Rich进度条对象
            use_cache: 是否使用缓存

        Returns:
            视频生成结果列表
        """
        logger.info(f"批量生成视频: {len(shots)}个镜头")

        # 准备任务列表
        tasks = []
        for shot in shots:
            task = {
                "prompt": shot["visual_prompt"],
                "img_url": shot.get("img_url"),  # 首帧图URL（可选）
                "audio_text": shot.get("audio_text"),  # 旁白文本（可选，用于音画同步）
                "duration": shot.get("duration", 3),
                "resolution": shot.get("resolution", "720P"),
                "aspect_ratio": shot.get("aspect_ratio", "9:16"),
                "use_cache": use_cache,
            }
            tasks.append(task)

        # 进度回调
        async def progress_callback(completed: int, total: int):
            if progress and task_id:
                progress.update_task(task_id, advance=1)

        # 批量生成
        results = await self.generate_batch(tasks, progress_callback)

        return results

    async def download_video(
        self,
        video_url: str,
        output_path: str,
    ) -> str:
        """下载视频.

        Args:
            video_url: 视频URL
            output_path: 输出路径

        Returns:
            下载的文件路径
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        async with aiohttp.ClientSession() as session:
            async with session.get(video_url, timeout=aiohttp.ClientTimeout(total=300)) as response:
                if response.status == 200:
                    with open(output_path, "wb") as f:
                        async for chunk in response.content.iter_chunked(8192):
                            f.write(chunk)
                    logger.info(f"视频已下载: {output_path}")
                    return str(output_path)
                else:
                    raise APIError(f"下载失败: HTTP {response.status}")
