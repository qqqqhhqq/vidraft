"""Audio generation client for Volcengine TTS."""

import hashlib
import hmac
import json
import logging
import base64
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote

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
    """音频生成客户端 - 火山引擎TTS."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        max_concurrent: Optional[int] = None,
        cache_enabled: bool = True,
    ):
        """初始化音频生成客户端.

        Args:
            api_key: API密钥（暂未使用）
            max_concurrent: 最大并发数
            cache_enabled: 是否启用缓存
        """
        settings = get_settings()

        max_concurrent = max_concurrent or 5
        base_url = "https://openspeech.bytedance.com"  # 火山引擎TTS API端点

        super().__init__(
            api_key="",  # 不使用api_key字段
            base_url=base_url,
            max_concurrent=max_concurrent,
            timeout=60,
        )

        self.cache_enabled = cache_enabled
        self.cache_dir = Path(settings.cache.audio_dir)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        # 火山引擎TTS配置
        self.app_id = settings.volcengine.tts_app_id
        self.access_token = settings.volcengine.tts_access_token
        self.secret_key = settings.volcengine.tts_secret_key
        self.cluster = settings.volcengine.tts_cluster
        self.default_voice = settings.volcengine.tts_default_voice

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

    def _generate_signature(self, request_params: dict) -> str:
        """生成API签名.

        Args:
            request_params: 请求参数字典

        Returns:
            签名字符串
        """
        # 按字母顺序排序参数
        sorted_params = sorted(request_params.items())

        # 构造查询字符串
        query_str = "&".join([f"{k}={quote(str(v), safe='')}" for k, v in sorted_params])

        # 构造签名字符串
        sign_str = f"GET&{quote('/api/v1/tts', safe='')}&{quote(query_str, safe='')}"

        # HMAC-SHA256签名
        signature = hmac.new(
            self.secret_key.encode('utf-8'),
            sign_str.encode('utf-8'),
            hashlib.sha256
        ).digest()

        # Base64编码
        signature_b64 = base64.b64encode(signature).decode('utf-8')

        return signature_b64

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
            voice: 音色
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

        try:
            # 准备请求参数
            request_params = {
                "app": self.app_id,
                "language": "zh",
                "text": text,
                "voice": voice,
                "speed": str(int(rate * 100)),  # 转换为百分比
                "format": "mp3",
                "sample_rate": "22050",
            }

            # 生成签名
            signature = self._generate_signature(request_params)

            # 构造完整URL
            url = f"{self.base_url}/api/v1/tts"

            # 添加认证头
            headers = {
                "Authorization": f"Bearer {self.access_token}:{signature}",
            }

            # 构造查询字符串
            query_str = "&".join([f"{k}={quote(str(v), safe='')}" for k, v in sorted(request_params.items())])
            full_url = f"{url}?{query_str}"

            async with aiohttp.ClientSession() as session:
                async with session.get(
                    full_url,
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
            if response_data.get("code") == 0 and response_data.get("data"):
                audio_base64 = response_data["data"]
                # 解码Base64音频数据
                audio_bytes = base64.b64decode(audio_base64)

                # 保存音频文件
                with open(output_path, "wb") as f:
                    f.write(audio_bytes)

                # 保存到缓存
                if use_cache:
                    cache_key = self._get_cache_key(text, voice)
                    self._save_to_cache(cache_key, str(output_path))

                logger.info(f"音频生成完成: {output_path}")

                return AudioGenerationResult(
                    audio_id=output_path.stem,
                    status="success",
                    audio_path=str(output_path),
                )
            else:
                error_msg = response_data.get("message", "未知错误")
                raise APIError(f"TTS生成失败: {error_msg}")

        except Exception as e:
            logger.error(f"音频生成失败: {e}")
            # 返回失败结果而不是抛出异常，让调用者能够处理
            return AudioGenerationResult(
                audio_id="",
                status="failed",
                audio_path=None,
            )

    async def generate_from_shots(
        self,
        shots: list[dict[str, Any]],
        voice: Optional[str] = None,
        use_cache: bool = True,
    ) -> list[AudioGenerationResult]:
        """从镜头列表批量生成音频.

        Args:
            shots: 镜头列表，每个镜头包含 text 或 audio_text
            voice: 音色
            use_cache: 是否使用缓存

        Returns:
            音频生成结果列表
        """
        logger.info(f"批量生成音频: {len(shots)}个镜头")

        # 准备任务列表
        tasks = []
        for i, shot in enumerate(shots):
            # 支持 text 和 audio_text 两种键名
            text_content = shot.get("text") or shot.get("audio_text", "")
            task = {
                "text": text_content,
                "voice": voice or self.default_voice,
                "output_filename": f"audio_{i:03d}.mp3",
                "use_cache": use_cache,
            }
            tasks.append(task)

        # 批量生成
        raw_results = await self.generate_batch(tasks)

        # 将 None 值转换为失败的结果对象
        results = []
        for i, result in enumerate(raw_results):
            if result is None:
                # 创建失败的结果对象
                results.append(AudioGenerationResult(
                    audio_id=f"audio_{i}",
                    status="failed",
                    audio_path=None,
                ))
            else:
                results.append(result)

        return results
