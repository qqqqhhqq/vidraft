"""Base client for API interactions."""

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

import aiohttp
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger(__name__)


class APIError(Exception):
    """API error base class."""

    pass


class RateLimitError(APIError):
    """Rate limit exceeded."""

    pass


class TimeoutError(APIError):
    """Request timeout."""

    pass


class TaskFailedError(APIError):
    """Task execution failed."""

    pass


class BaseAPIClient(ABC):
    """Base API client with common functionality."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        max_concurrent: int = 5,
        timeout: int = 600,
        sequential_mode: bool = False,
        delay_between_requests: float = 2.0,
    ):
        """Initialize base client.

        Args:
            api_key: API密钥
            base_url: API基础URL
            max_concurrent: 最大并发数
            timeout: 超时时间(秒)
            sequential_mode: 是否使用顺序生成模式（避免API限流）
            delay_between_requests: 顺序模式下请求之间的延迟（秒）
        """
        self.api_key = api_key
        self.base_url = base_url
        self.max_concurrent = max_concurrent
        self.timeout = timeout
        self.sequential_mode = sequential_mode
        self.delay_between_requests = delay_between_requests
        self.semaphore = asyncio.Semaphore(max_concurrent)

    def _get_headers(self) -> dict[str, str]:
        """获取请求头."""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((aiohttp.ClientError, asyncio.TimeoutError)),
    )
    async def _post(
        self,
        endpoint: str,
        data: dict[str, Any],
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """发送POST请求.

        Args:
            endpoint: API端点
            data: 请求数据
            headers: 额外的请求头

        Returns:
            响应数据
        """
        url = f"{self.base_url}{endpoint}"
        req_headers = {**self._get_headers(), **(headers or {})}

        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                json=data,
                headers=req_headers,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as response:
                if response.status == 429:
                    raise RateLimitError("API rate limit exceeded")
                elif response.status >= 400:
                    error_text = await response.text()
                    raise APIError(f"API error {response.status}: {error_text}")

                return await response.json()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((aiohttp.ClientError, asyncio.TimeoutError)),
    )
    async def _get(
        self,
        endpoint: str,
        params: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """发送GET请求.

        Args:
            endpoint: API端点
            params: 查询参数
            headers: 额外的请求头

        Returns:
            响应数据
        """
        url = f"{self.base_url}{endpoint}"
        req_headers = {**self._get_headers(), **(headers or {})}

        async with aiohttp.ClientSession() as session:
            async with session.get(
                url,
                params=params,
                headers=req_headers,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as response:
                if response.status == 429:
                    raise RateLimitError("API rate limit exceeded")
                elif response.status >= 400:
                    error_text = await response.text()
                    raise APIError(f"API error {response.status}: {error_text}")

                return await response.json()

    @abstractmethod
    async def generate(self, **kwargs) -> Any:
        """生成内容 - 子类实现."""
        pass

    def _create_failed_result(self, error: Exception) -> Any:
        """创建失败的结果对象 - 子类可重写.

        Args:
            error: 异常对象

        Returns:
            失败的结果对象
        """
        # 默认返回None，子类应该重写此方法返回适当的结果对象
        return None

    async def generate_batch(
        self,
        items: list[dict[str, Any]],
        progress_callback: Optional[callable] = None,
    ) -> list[Any]:
        """批量生成.

        Args:
            items: 生成任务列表
            progress_callback: 进度回调函数

        Returns:
            生成结果列表
        """
        results = []
        total = len(items)

        async def process_with_semaphore(item: dict[str, Any], index: int) -> tuple[int, Any]:
            async with self.semaphore:
                try:
                    result = await self.generate(**item)
                    if progress_callback:
                        await progress_callback(index + 1, total)
                    return (index, result)
                except Exception as e:
                    logger.error(f"任务 {index} 失败: {e}")
                    if progress_callback:
                        await progress_callback(index + 1, total)
                    # 返回失败的结果对象而不是None
                    return (index, self._create_failed_result(e))

        # 顺序生成模式（避免API限流）
        if self.sequential_mode:
            logger.info(f"使用顺序生成模式，共 {total} 个任务，请求间隔 {self.delay_between_requests} 秒")
            completed = []
            for i, item in enumerate(items):
                result = await process_with_semaphore(item, i)
                completed.append(result)
                # 最后一个任务不延迟
                if i < total - 1:
                    await asyncio.sleep(self.delay_between_requests)
        else:
            # 并发生成模式
            logger.info(f"使用并发生成模式，最大并发数: {self.max_concurrent}")
            tasks = [process_with_semaphore(item, i) for i, item in enumerate(items)]
            completed = await asyncio.gather(*tasks)

        # 按原始顺序排序
        completed.sort(key=lambda x: x[0])
        results = [result for _, result in completed]

        return results
