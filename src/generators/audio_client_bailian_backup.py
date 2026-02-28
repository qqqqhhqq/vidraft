"""Audio generation client for TTS."""

import hashlib
import hmac
import json
import logging
import base64
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import aiohttp

from src.config import get_settings
from src.generators.base_client import APIError, BaseAPIClient

logger = logging.getLogger(__name__)


class AudioGenerationResult:
    """音频生成结果."""

    def __init__(
        self,
        audio_id: str,
        status: str,
        audio_path: Optional[str] = None,
        audio_url: Optional[str] = None,
        duration: float = 0.0,
        metadata: Optional[dict] = None,
    ):
        self.audio_id = audio_id
        self.status = status
        self.audio_path = audio_path
        self.audio_url = audio_url
        self.duration = duration
        self.metadata = metadata or {}

    def is_successful(self) -> bool:
        """是否成功."""
        return self.status == "success" and self.audio_path is not None


class AudioGeneratorClient(BaseAPIClient):
    """音频生成客户端 - TTS."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        max_concurrent: Optional[int] = None,
        cache_enabled: bool = True,
    ):
        """初始化音频生成客户端.

        Args:
            api_key: API密钥，默认从配置读取
            max_concurrent: 最大并发数
            cache_enabled: 是否启用缓存
        """
        settings = get_settings()

        api_key = api_key or settings.bailian.api_key
        max_concurrent = max_concurrent or 5  # 音频生成可以更激进

        # 使用百炼TTS API
        base_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2audio"

        super().__init__(
            api_key=api_key,
            base_url=base_url,
            max_concurrent=max_concurrent,
            timeout=60,  # 音频生成超时较短
        )

        self.cache_enabled = cache_enabled
        self.cache_dir = Path(settings.cache.audio_dir)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.model = settings.bailian.audio_model
        self.default_voice = settings.bailian.default_voice
        self.output_dir = Path("./outputs/audio")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_key(self, text: str, voice: str) -> str:
        """生成缓存键."""
        content = f"{text}_{voice}"
        return hashlib.md5(content.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[str]:
        """从缓存加载音频文件路径."""
        if not self.cache_enabled:
            return None

        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, encoding="utf-8") as f:
                    data = json.load(f)
                    audio_path = data.get("audio_path")
                    if audio_path and Path(audio_path).exists():
                        return audio_path
            except Exception as e:
                logger.warning(f"缓存读取失败: {e}")
        return None

    def _save_to_cache(self, cache_key: str, audio_path: str) -> None:
        """保存到缓存."""
        if not self.cache_enabled:
            return

        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump({"audio_path": audio_path}, f, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"缓存保存失败: {e}")

    async def generate(
        self,
        text: str,
        voice: Optional[str] = None,
        rate: float = 1.0,
        output_filename: Optional[str] = None,
        use_cache: bool = True,
    ) -> AudioGenerationResult:
        """生成音频（TTS）.

        Args:
            text: 文本内容
            voice: 音色 (默认zhixiaobai)
            rate: 语速 (0.5-2.0)
            output_filename: 输出文件名
            use_cache: 是否使用缓存

        Returns:
            音频生成结果
        """
        voice = voice or self.default_voice

        # 检查缓存
        if use_cache:
            cache_key = self._get_cache_key(text, voice)
            cached_path = self._load_from_cache(cache_key)
            if cached_path:
                logger.info("从缓存加载音频")
                return AudioGenerationResult(
                    audio_id=Path(cached_path).stem,
                    status="success",
                    audio_path=cached_path,
                )

        logger.info(f"生成音频: text长度={len(text)}, voice={voice}")

        # 生成输出文件名
        if output_filename is None:
            audio_id = hashlib.md5(f"{text}_{voice}".encode()).hexdigest()[:12]
            output_filename = f"{audio_id}.mp3"

        output_path = self.output_dir / output_filename

        # 构建请求
        request_data = {
            "model": self.model,
            "input": {
                "text": text,
            },
            "parameters": {
                "text_type": "PlainText",
                "sample_rate": 22050,
                "format": "mp3",
                "voice": voice,
                "rate": rate,
            },
        }

        try:
            # 调用TTS API（同步调用）
            headers = {
                **self._get_headers(),
            }

            url = f"{self.base_url}/generation"

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json=request_data,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as response:
                    if response.status == 429:
                        raise APIError("Rate limit exceeded")
                    elif response.status >= 400:
                        error_text = await response.text()
                        raise APIError(f"TTS API error {response.status}: {error_text}")

                    response_data = await response.json()

            # 解析响应
            if response_data.get("output"):
                audio_url = response_data["output"].get("audio_url")
            else:
                raise APIError(f"响应中没有audio_url: {response_data}")

            # 下载音频
            await self._download_audio(audio_url, output_path)

            # 保存到缓存
            if use_cache:
                cache_key = self._get_cache_key(text, voice)
                self._save_to_cache(cache_key, str(output_path))

            logger.info(f"音频生成完成: {output_path}")

            return AudioGenerationResult(
                audio_id=output_path.stem,
                status="success",
                audio_path=str(output_path),
                audio_url=audio_url,
            )

        except Exception as e:
            logger.error(f"音频生成失败: {e}")
            raise

    async def _download_audio(self, url: str, output_path: Path) -> None:
        """下载音频文件.

        Args:
            url: 音频URL
            output_path: 输出路径
        """
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=60)) as response:
                if response.status == 200:
                    with open(output_path, "wb") as f:
                        async for chunk in response.content.iter_chunked(8192):
                            f.write(chunk)
                else:
                    raise APIError(f"下载音频失败: HTTP {response.status}")

    async def generate_from_shots(
        self,
        shots: list[dict[str, Any]],
        voice: Optional[str] = None,
        use_cache: bool = True,
    ) -> list[AudioGenerationResult]:
        """从镜头列表批量生成音频.

        Args:
            shots: 镜头列表，每个镜头包含 audio_text
            voice: 音色
            use_cache: 是否使用缓存

        Returns:
            音频生成结果列表
        """
        logger.info(f"批量生成音频: {len(shots)}个镜头")

        # 准备任务列表
        tasks = []
        for i, shot in enumerate(shots):
            task = {
                "text": shot.get("text") or shot.get("audio_text", ""),
                "voice": voice or self.default_voice,
                "output_filename": f"audio_{i:03d}.mp3",
                "use_cache": use_cache,
            }
            tasks.append(task)

        # 批量生成
        results = await self.generate_batch(tasks)

        return results
