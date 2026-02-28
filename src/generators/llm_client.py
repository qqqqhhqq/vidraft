"""Unified LLM client supporting both Volcengine and Bailian."""

import json
import logging
from typing import Any, Optional

import aiohttp
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.config import get_settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """LLM error base class."""
    pass


class UnifiedLLMClient:
    """Unified LLM client supporting multiple providers."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize LLM client.

        Args:
            api_key: API密钥，默认从配置读取
        """
        settings = get_settings()

        # 根据llm_provider配置选择API提供商（用于文案/分镜头）
        self.api_provider = getattr(settings, 'llm_provider', 'bailian')

        if self.api_provider == "volcengine":
            api_key = api_key or settings.volcengine.api_key
            self.base_url = "https://ark.cn-beijing.volces.com/api/v3"
            self.model = settings.volcengine.llm_model
            self.temperature = settings.volcengine.llm_temperature
            self.max_tokens = settings.volcengine.llm_max_tokens
        else:  # bailian
            api_key = api_key or settings.bailian.api_key
            self.base_url = None  # Dashscope uses SDK
            self.model = settings.bailian.llm_model
            self.temperature = settings.bailian.llm_temperature
            self.max_tokens = settings.bailian.llm_max_tokens

            # 配置Dashscope
            import dashscope
            dashscope.api_key = api_key

        self.api_key = api_key

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((LLMError, Exception)),
    )
    def call(self, prompt: str, **kwargs) -> str:
        """调用LLM生成文本.

        Args:
            prompt: 提示词
            **kwargs: 额外参数

        Returns:
            生成的文本
        """
        temperature = kwargs.get('temperature', self.temperature)
        max_tokens = kwargs.get('max_tokens', self.max_tokens)

        if self.api_provider == "volcengine":
            return self._call_volcengine(prompt, temperature, max_tokens)
        else:
            return self._call_bailian(prompt, temperature, max_tokens)

    def _call_volcengine(self, prompt: str, temperature: float, max_tokens: int) -> str:
        """调用火山方舟LLM.

        Args:
            prompt: 提示词
            temperature: 温度参数
            max_tokens: 最大tokens

        Returns:
            生成的文本
        """
        # 使用火山方舟的responses API（多模态）
        url = f"{self.base_url}/responses"

        payload = {
            "model": self.model,
            "input": [{
                "role": "user",
                "content": [{
                    "type": "input_text",
                    "text": prompt
                }]
            }]
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json; charset=utf-8"
        }

        try:
            import requests
            # 手动序列化 JSON，确保中文不被转义 (ensure_ascii=False)
            json_data = json.dumps(payload, ensure_ascii=False)
            # 增加超时时间以支持复杂提示词（如分镜头生成）
            response = requests.post(url, data=json_data, headers=headers, timeout=300)  # 增加到5分钟
            result = response.json()

            if response.status_code == 200:
                # 火山方舟responses格式: 找到type为"message"的输出项
                if result.get("output") and len(result["output"]) > 0:
                    # 查找type为"message"的项（跳过"reasoning"等）
                    message_item = None
                    for item in result["output"]:
                        if item.get("type") == "message":
                            message_item = item
                            break

                    if message_item:
                        content = message_item.get("content", [])
                        if content and len(content) > 0:
                            return content[0].get("text", "")

                raise LLMError(f"响应格式异常: {result}")
            else:
                error_msg = result.get("error", {}).get("message", str(result))
                raise LLMError(f"API调用失败 {response.status_code}: {error_msg}")

        except Exception as e:
            if isinstance(e, LLMError):
                raise
            raise LLMError(f"LLM调用异常: {e}")

    def _call_bailian(self, prompt: str, temperature: float, max_tokens: int) -> str:
        """调用阿里百炼LLM.

        Args:
            prompt: 提示词
            temperature: 温度参数
            max_tokens: 最大tokens

        Returns:
            生成的文本
        """
        try:
            from dashscope import Generation

            response = Generation.call(
                model=self.model,
                prompt=prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                result_format='message'
            )

            if response.status_code == 200:
                # 百炼格式: output.choices[0].message.content
                if response.output and response.output.choices:
                    return response.output.choices[0].message.content
                else:
                    raise LLMError(f"响应格式异常: {response}")
            else:
                error_msg = response.message or "未知错误"
                raise LLMError(f"API调用失败 {response.status_code}: {error_msg}")

        except Exception as e:
            if isinstance(e, LLMError):
                raise
            raise LLMError(f"LLM调用异常: {e}")

    def _sync_request(self, url: str, payload: dict, headers: dict):
        """同步HTTP请求."""
        import requests
        # 手动序列化 JSON，确保中文不被转义 (ensure_ascii=False)
        json_data = json.dumps(payload, ensure_ascii=False)
        # 确保 Content-Type 包含 charset=utf-8
        headers = {**headers, "Content-Type": "application/json; charset=utf-8"}
        return requests.post(url, data=json_data, headers=headers, timeout=60)
