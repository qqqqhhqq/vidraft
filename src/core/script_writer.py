"""Script writer module for generating Douyin-style video scripts."""

import hashlib
import json
import logging
from datetime import datetime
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
from src.models import DouyinMetadata, DouyinScript, Section, SectionType
from src.utils.json_parser import parse_llm_json

logger = logging.getLogger(__name__)


class ScriptGenerationError(Exception):
    """Script generation error."""

    pass


class ScriptWriter:
    """文案生成器 - 生成抖音爆款视频文案."""

    def __init__(self, api_key: Optional[str] = None, cache_enabled: Optional[bool] = None):
        """初始化文案生成器.

        Args:
            api_key: API密钥，默认从配置读取
            cache_enabled: 是否启用缓存，默认从配置读取
        """
        settings = get_settings()

        self.cache_enabled = cache_enabled if cache_enabled is not None else settings.cache.enabled
        self.cache_dir = Path(settings.cache.scripts_dir)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        # 使用统一的LLM客户端
        self.llm_client = UnifiedLLMClient(api_key=api_key)

        # 抖音文案结构时长配置
        self.douyin_structure = settings.douyin.script_structure

    def _get_cache_key(self, concept: str, duration: int, style: str) -> str:
        """生成缓存键."""
        content = f"{concept}_{duration}_{style}"
        return hashlib.md5(content.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[dict[str, Any]]:
        """从缓存加载文案."""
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
        """保存文案到缓存."""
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
        prompt_file = Path(__file__).parent.parent.parent / "prompts" / "script_douyin.txt"
        if not prompt_file.exists():
            raise ScriptGenerationError(f"提示词模板不存在: {prompt_file}")

        with open(prompt_file, encoding="utf-8") as f:
            return f.read()

    def _call_llm(self, prompt: str) -> str:
        """调用LLM生成文案."""
        try:
            response = self.llm_client.call(prompt)
            return response
        except LLMError as e:
            raise ScriptGenerationError(f"LLM调用失败: {e}")

    def _parse_llm_response(self, response: str) -> dict[str, Any]:
        """解析LLM响应为结构化数据."""
        try:
            return parse_llm_json(response)
        except ValueError as e:
            raise ScriptGenerationError(f"LLM返回的不是有效的JSON格式: {e}")

    def _parse_sections(self, sections_data: list[dict]) -> list[Section]:
        """解析段落数据."""
        sections = []
        for i, item in enumerate(sections_data):
            try:
                section = Section(
                    section_id=item.get("section_id", f"s{i+1}"),
                    type=SectionType(item["type"]),
                    content=item["content"],
                    duration=float(item["duration"]),
                    visual_cue=item["visual_cue"],
                    subtitle_style=item.get("subtitle_style", "normal"),
                )
                sections.append(section)
            except Exception as e:
                logger.warning(f"段落解析失败: {e}")

        return sections

    def generate(
        self,
        analysis: dict[str, Any],
        duration: int = 60,
        target_audience: str = "大学生",
        style: str = "douyin_viral",
        use_cache: bool = True,
    ) -> DouyinScript:
        """生成抖音视频文案.

        Args:
            analysis: 需求分析结果
            duration: 视频时长(秒)
            target_audience: 目标受众
            style: 文案风格
            use_cache: 是否使用缓存

        Returns:
            抖音文案对象
        """
        concept = analysis.get("concepts", [{}])[0].get("name", "未知概念")
        logger.info(f"生成文案: {concept}, 时长: {duration}秒, 风格: {style}")

        # 检查缓存
        if use_cache:
            cache_key = self._get_cache_key(concept, duration, style)
            cached = self._load_from_cache(cache_key)
            if cached:
                logger.info("从缓存加载文案")
                return self._parse_script_from_dict(cached)

        # 加载提示词模板
        template = self._load_prompt_template()

        # 构建提示词
        analysis_json = json.dumps(analysis, ensure_ascii=False, indent=2)
        prompt = template.format(
            analysis=analysis_json,
            duration=duration,
            target_audience=target_audience,
        )

        # 调用LLM
        logger.info("调用LLM生成文案...")
        response = self._call_llm(prompt)

        # 解析响应
        result = self._parse_llm_response(response)

        # 构建文案对象
        script = self._parse_script_from_dict(result)

        # 保存到缓存
        if use_cache:
            self._save_to_cache(cache_key, result)

        logger.info(f"文案生成完成: {script.word_count}字")
        return script

    def _parse_script_from_dict(self, data: dict) -> DouyinScript:
        """从字典构建文案对象."""
        # 解析段落
        sections = self._parse_sections(data.get("sections", []))

        # 计算总时长
        total_duration = sum(section.duration for section in sections)

        # 解析抖音元数据
        douyin_metadata = None
        if "douyin_metadata" in data:
            metadata = data["douyin_metadata"]
            douyin_metadata = DouyinMetadata(
                suggested_title=metadata["suggested_title"],
                description=metadata["description"],
                hashtags=metadata["hashtags"],
                cover_text=metadata["cover_text"],
            )

        # 构建文案对象
        script = DouyinScript(
            title=data["title"],
            total_duration=total_duration,
            word_count=data.get("word_count", 0),
            sections=sections,
            full_text=data.get("full_text", ""),
            douyin_metadata=douyin_metadata,
        )

        return script

    def generate_direct(
        self,
        concept: str,
        duration: int = 60,
        target_audience: str = "大学生",
        style: str = "douyin_viral",
        use_cache: bool = True,
    ) -> DouyinScript:
        """直接从概念生成文案(跳过需求分析).

        Args:
            concept: 学科概念
            duration: 视频时长(秒)
            target_audience: 目标受众
            style: 文案风格
            use_cache: 是否使用缓存

        Returns:
            抖音文案对象
        """
        # 创建简化的分析结果
        analysis = {
            "concepts": [
                {
                    "name": concept,
                    "definition": f"{concept}相关概念",
                    "key_points": [],
                    "difficulty_level": "intermediate",
                }
            ],
            "narrative_structure": {
                "type": style,
                "hook_strategy": "question_curiosity",
            },
            "visual_style": {
                "type": "dynamic_vivid",
                "animation_style": "fast_transition",
            },
            "duration_allocation": self.douyin_structure,
        }

        return self.generate(analysis, duration, target_audience, style, use_cache)
