"""Image generation client for Wanxiang t2i and Volcengine Ark APIs."""

import asyncio
import hashlib
import json
import logging
from pathlib import Path
from typing import Optional

import aiohttp

from src.config import get_settings
from src.generators.base_client import BaseAPIClient

logger = logging.getLogger(__name__)


class ImageGeneratorClient(BaseAPIClient):
    """图片生成客户端 - 支持百炼和火山方舟API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        cache_enabled: bool = True,
        sequential_mode: bool = False,
        delay_between_requests: float = 1.0,
    ):
        """初始化图片生成客户端.

        Args:
            api_key: API密钥，默认从配置读取
            cache_enabled: 是否启用缓存
            sequential_mode: 是否使用顺序生成模式（避免API限流）
            delay_between_requests: 顺序模式下请求之间的延迟（秒）
        """
        settings = get_settings()

        # 根据配置选择API提供商
        self.api_provider = getattr(settings, 'api_provider', 'volcengine')

        if self.api_provider == "volcengine":
            api_key = api_key or settings.volcengine.api_key
            base_url = "https://ark.cn-beijing.volces.com/api/v3"  # 火山方舟API端点
            self.model = settings.volcengine.image_model
            self.watermark = settings.volcengine.watermark
        else:  # bailian
            api_key = api_key or settings.bailian.api_key
            base_url = settings.bailian.image_base_url
            self.model = settings.bailian.image_model
            self.watermark = False  # 百炼不支持此参数

        super().__init__(
            api_key=api_key,
            base_url=base_url,
            timeout=60,
            sequential_mode=sequential_mode,
            delay_between_requests=delay_between_requests,
        )

        self.cache_enabled = cache_enabled
        self.cache_dir = Path(settings.cache.images_dir)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_key(self, prompt: str, size: str = "") -> str:
        """生成缓存键."""
        content = f"{self.api_provider}_{prompt}_{size}"
        return hashlib.md5(content.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[dict]:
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

    def _save_to_cache(self, cache_key: str, result: dict) -> None:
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
        size: str = "1280*1280",  # 可以是 768*2700 等
        use_cache: bool = True,
    ) -> dict:
        """
        生成图片.

        Args:
            prompt: 画面描述
            size: 图片尺寸，格式为 "宽*高"
            use_cache: 是否使用缓存

        Returns:
            生成结果，包含图片URL
        """
        # 检查缓存
        if use_cache:
            cache_key = self._get_cache_key(prompt, size)
            cached = self._load_from_cache(cache_key)
            if cached and cached.get("status") == "succeeded":
                logger.info("从缓存加载图片")
                return cached

        logger.info(f"生成图片: provider={self.api_provider}, {prompt[:50]}...")

        try:
            if self.api_provider == "volcengine":
                # 火山方舟格式
                # 将尺寸转换为火山方舟格式: 1K(1024x1024), 2K(1024x2048), 4K
                # 根据宽高比选择合适的尺寸
                size_mapping = {
                    "768*1360": "2K",  # 9:16竖屏
                    "1280*1280": "1K",  # 1:1方图
                    "1024*1024": "1K",
                    "768*2700": "2K",  # 超长竖屏
                }
                volc_size = size_mapping.get(size, "2K")

                payload = {
                    "model": self.model,
                    "prompt": prompt,
                    "size": volc_size,
                    "response_format": "url",
                    "stream": False,
                    "watermark": self.watermark
                }
                endpoint = "/images/generations"  # 正确的端点
            else:
                # 百炼格式
                payload = {
                    "model": self.model,
                    "input": {
                        "messages": [
                            {
                                "role": "user",
                                "content": [{"text": prompt}]
                            }
                        ]
                    },
                    "parameters": {
                        "size": size,
                        "n": 1,
                        "prompt_extend": True,
                    }
                }
                endpoint = ""

            # 发送请求
            headers = self._get_headers()
            # 确保 Content-Type 是 UTF-8 编码的 JSON
            headers["Content-Type"] = "application/json; charset=utf-8"
            url = f"{self.base_url}{endpoint}" if endpoint else self.base_url

            # 手动序列化 JSON，确保中文不被转义 (ensure_ascii=False)
            json_data = json.dumps(payload, ensure_ascii=False)

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    headers=headers,
                    data=json_data,
                    timeout=aiohttp.ClientTimeout(total=120)
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"HTTP {response.status}: {error_text}")

                    result = await response.json()

                    # 根据API提供商解析不同的响应格式
                    image_url = None

                    if self.api_provider == "volcengine":
                        # 火山方舟: {"data": [{"url": "..."}]}
                        if result.get("data") and len(result["data"]) > 0:
                            image_url = result["data"][0].get("url")
                    else:
                        # 百炼格式
                        if result.get("output"):
                            output = result["output"]
                            # 格式1: choices格式
                            if "choices" in output and len(output["choices"]) > 0:
                                content = output["choices"][0].get("message", {}).get("content", [])
                                if len(content) > 0 and "image" in content[0]:
                                    image_url = content[0]["image"]
                            # 格式2: results格式
                            elif "results" in output and len(output["results"]) > 0:
                                image_url = output["results"][0]["url"]

                    if image_url:
                        result_dict = {
                            "status": "succeeded",
                            "image_url": image_url,
                            "prompt": prompt,
                        }

                        # 保存到缓存
                        if use_cache:
                            self._save_to_cache(cache_key, result_dict)

                        return result_dict
                    else:
                        raise Exception(f"响应格式异常: {result}")

        except Exception as e:
            logger.error(f"图片生成失败: {e}")
            raise

    async def generate_for_shots(
        self,
        shots: list[dict],
        progress_callback: Optional[callable] = None,
        use_cache: bool = True,
    ) -> list[dict]:
        """
        为镜头列表批量生成首帧图.

        Args:
            shots: 镜头列表，每个镜头包含 visual_prompt
            progress_callback: 进度回调
            use_cache: 是否使用缓存

        Returns:
            图片URL列表（与shots一一对应）
        """
        logger.info(f"批量生成首帧图: {len(shots)}个")

        image_urls = []

        for i, shot in enumerate(shots):
            try:
                # 生成图片
                result = await self.generate(
                    prompt=shot["visual_prompt"],
                    size="768*1360",  # 9:16竖屏比例
                    use_cache=use_cache,
                )

                if result["status"] == "succeeded":
                    image_urls.append(result["image_url"])
                    logger.info(f"✅ 图片生成成功 [{i+1}/{len(shots)}]")
                else:
                    logger.warning(f"⚠️  图片生成失败 [{i+1}/{len(shots)}]")
                    image_urls.append(None)  # 使用None标记失败

                # 进度回调
                if progress_callback:
                    await progress_callback(i + 1, len(shots))

                # 避免API限流
                await asyncio.sleep(1)

            except Exception as e:
                logger.error(f"生成图片失败 [{i+1}/{len(shots)}]: {e}")
                image_urls.append(None)

        return image_urls
