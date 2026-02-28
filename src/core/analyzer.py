"""Demand analyzer module for analyzing concepts."""

import hashlib
import json
import logging
from pathlib import Path
from typing import Any, Optional

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.config import get_settings
from src.generators.llm_client import UnifiedLLMClient, LLMError
from src.models import Concept
from src.utils.json_parser import parse_llm_json

logger = logging.getLogger(__name__)


class AnalysisError(Exception):
    """Analysis error."""

    pass


class DemandAnalyzer:
    """需求分析器 - 分析学科概念并提供抖音优化建议."""

    def __init__(self, api_key: Optional[str] = None, cache_enabled: Optional[bool] = None):
        """初始化分析器.

        Args:
            api_key: API密钥，默认从配置读取
            cache_enabled: 是否启用缓存，默认从配置读取
        """
        settings = get_settings()

        self.cache_enabled = cache_enabled if cache_enabled is not None else settings.cache.enabled
        self.cache_dir = Path(settings.cache.analysis_dir)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        # 使用统一的LLM客户端
        self.llm_client = UnifiedLLMClient(api_key=api_key)

    def _get_cache_key(self, concept: str, target_audience: str, duration: int) -> str:
        """生成缓存键."""
        content = f"{concept}_{target_audience}_{duration}"
        return hashlib.md5(content.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[dict[str, Any]]:
        """从缓存加载分析结果."""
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
        """保存分析结果到缓存."""
        if not self.cache_enabled:
            return

        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"缓存保存失败: {e}")

    def _load_prompt_template(self) -> str:
        """加载提示词模板."""
        prompt_file = Path(__file__).parent.parent.parent / "prompts" / "analyze.txt"
        if not prompt_file.exists():
            raise AnalysisError(f"提示词模板不存在: {prompt_file}")

        with open(prompt_file, encoding="utf-8") as f:
            return f.read()

    def _call_llm(self, prompt: str) -> str:
        """调用LLM生成分析结果.

        Args:
            prompt: 提示词

        Returns:
            LLM生成的文本

        Raises:
            AnalysisError: LLM调用失败
        """
        try:
            response = self.llm_client.call(prompt)
            return response
        except LLMError as e:
            raise AnalysisError(f"LLM调用失败: {e}")
        """调用LLM生成分析结果."""
        try:
            response = Generation.call(
                model=self.llm_model,
                prompt=prompt,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                result_format="message",
            )

            if response.status_code == 200:
                return response.output.choices[0].message.content
            else:
                raise AnalysisError(f"LLM调用失败: {response.message}")

        except Exception as e:
            logger.error(f"LLM调用异常: {e}")
            raise AnalysisError(f"LLM调用异常: {e}")

    def _parse_llm_response(self, response: str) -> dict[str, Any]:
        """解析LLM响应为结构化数据."""
        try:
            return parse_llm_json(response)
        except ValueError as e:
            raise AnalysisError(f"LLM返回的不是有效的JSON格式: {e}")

    def analyze(
        self,
        concept: str,
        target_audience: str = "大学生",
        duration: int = 60,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        """分析学科概念.

        Args:
            concept: 学科概念
            target_audience: 目标受众
            duration: 视频时长(秒)
            use_cache: 是否使用缓存

        Returns:
            分析结果字典，包含:
            - concepts: 概念列表
            - narrative_structure: 叙事结构
            - visual_style: 视觉风格
            - duration_allocation: 时长分配
            - douyin_optimization: 抖音优化建议
        """
        logger.info(f"分析概念: {concept}, 受众: {target_audience}, 时长: {duration}秒")

        # 检查缓存
        if use_cache:
            cache_key = self._get_cache_key(concept, target_audience, duration)
            cached = self._load_from_cache(cache_key)
            if cached:
                logger.info("从缓存加载分析结果")
                return cached

        # 加载提示词模板
        template = self._load_prompt_template()

        # 构建提示词
        prompt = template.format(
            concept=concept,
            target_audience=target_audience,
            duration=duration,
        )

        # 调用LLM
        logger.info("调用LLM进行分析...")
        response = self._call_llm(prompt)

        # 解析响应
        result = self._parse_llm_response(response)

        # 验证结果结构
        required_keys = [
            "concepts",
            "narrative_structure",
            "visual_style",
            "duration_allocation",
            "douyin_optimization",
        ]
        for key in required_keys:
            if key not in result:
                logger.warning(f"分析结果缺少关键字段: {key}")

        # 保存到缓存
        if use_cache:
            self._save_to_cache(cache_key, result)

        logger.info("概念分析完成")
        return result

    def extract_concepts(self, analysis: dict[str, Any]) -> list[Concept]:
        """从分析结果中提取概念列表.

        Args:
            analysis: 分析结果字典

        Returns:
            概念对象列表
        """
        concepts = []
        for item in analysis.get("concepts", []):
            try:
                concept = Concept(
                    name=item["name"],
                    definition=item["definition"],
                    key_points=item["key_points"],
                    difficulty_level=item["difficulty_level"],
                )
                concepts.append(concept)
            except Exception as e:
                logger.warning(f"概念提取失败: {e}")

        return concepts
