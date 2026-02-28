"""Cover text generator for Douyin videos."""

import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dashscope import Generation

from src.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class CoverText:
    """封面文字."""

    main_title: str  # 主标题（大字，居中）
    subtitle: str  # 副标题（小字）
    accent_text: str  # 强调文字（可选，高亮）
    cta_text: str  # 行动号召（可选，如"关注我了解更多"）


class CoverGenerator:
    """封面文字生成器 - 生成抖音视频封面文字."""

    def __init__(self, cache_enabled: bool = True):
        """初始化封面文字生成器.

        Args:
            cache_enabled: 是否启用缓存
        """
        self.settings = get_settings()
        self.cache_enabled = cache_enabled
        self.cache_dir = Path(self.settings.cache.analysis_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        concept: str,
        title: str,
        hook: str,
        style: str = "douyin_viral",
        use_cache: bool = True,
    ) -> CoverText:
        """生成封面文字.

        Args:
            concept: 核心概念
            title: 视频标题
            hook: 黄金3秒钩子
            style: 封面风格
            use_cache: 是否使用缓存

        Returns:
            封面文字对象
        """
        cache_key = self._get_cache_key(concept, title, hook, style)

        if use_cache and self.cache_enabled:
            cached = self._load_from_cache(cache_key)
            if cached:
                logger.info(f"封面文字缓存命中: {cache_key}")
                return CoverText(**cached)

        # 生成封面文字
        cover_text = self._generate_cover_text(concept, title, hook, style)

        # 保存缓存
        if self.cache_enabled:
            self._save_to_cache(cache_key, cover_text)

        return cover_text

    def _get_cache_key(self, concept: str, title: str, hook: str, style: str) -> str:
        """生成缓存键."""
        content_str = f"{concept}|{title}|{hook}|{style}"
        return hashlib.md5(content_str.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> dict[str, Any] | None:
        """从缓存加载."""
        cache_file = self.cache_dir / f"cover_{cache_key}.json"

        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data
            except Exception as e:
                logger.warning(f"加载缓存失败: {e}")

        return None

    def _save_to_cache(self, cache_key: str, cover_text: CoverText) -> None:
        """保存到缓存."""
        cache_file = self.cache_dir / f"cover_{cache_key}.json"

        try:
            data = {
                "main_title": cover_text.main_title,
                "subtitle": cover_text.subtitle,
                "accent_text": cover_text.accent_text,
                "cta_text": cover_text.cta_text,
            }
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"保存缓存失败: {e}")

    def _generate_cover_text(
        self, concept: str, title: str, hook: str, style: str
    ) -> CoverText:
        """调用LLM生成封面文字."""
        prompt = self._build_prompt(concept, title, hook, style)

        try:
            response = Generation.call(
                model=self.settings.bailian.llm_model,
                prompt=prompt,
                max_tokens=500,
                temperature=0.8,
                api_key=self.settings.bailian.api_key,
            )

            if response.status_code == 200:
                result_text = response.output.text
                cover_text = self._parse_cover_text(result_text)
                return cover_text
            else:
                logger.error(f"LLM调用失败: {response.message}")
                return self._get_default_cover(concept, title)

        except Exception as e:
            logger.error(f"生成封面文字失败: {e}")
            return self._get_default_cover(concept, title)

    def _build_prompt(self, concept: str, title: str, hook: str, style: str) -> str:
        """构建提示词."""
        return f"""你是一位抖音封面设计专家。请为以下教育类视频生成吸引人的封面文字。

【核心概念】
{concept}

【视频标题】
{title}

【黄金3秒钩子】
{hook}

【封面风格】
{style}

【抖音封面文字特点】
1. 主标题：2-6个字，大字号，居中，抓眼球
2. 副标题：8-12个字，补充说明，小字号
3. 强调文字：1-2个关键词，高亮颜色
4. 简洁有力，直击痛点
5. 使用疑问句、感叹句更有冲击力

【字数限制】
- 主标题：2-6字（必须）
- 副标题：8-12字（必须）
- 强调文字：1-2字（可选）
- CTA文字：8字以内（可选）

【输出格式】
请按以下JSON格式输出：
{{
  "main_title": "主标题",
  "subtitle": "副标题",
  "accent_text": "强调文字",
  "cta_text": "行动号召"
}}

【示例】
概念：认知失调
标题：为什么你死活不肯认错？
钩子：你有没有发现，有些人明明错了，却死活不肯承认？

输出：
{{
  "main_title": "死不认错",
  "subtitle": "原来是大脑在保护你",
  "accent_text": "大脑",
  "cta_text": "关注我了解更多心理知识"
}}

请为这个视频生成封面文字（只返回JSON）："""

    def _parse_cover_text(self, text: str) -> CoverText:
        """解析封面文字."""
        try:
            # 尝试解析JSON
            import re

            # 查找JSON部分
            json_match = re.search(r"\{.*\}", text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                data = json.loads(json_str)

                return CoverText(
                    main_title=data.get("main_title", "")[:6],
                    subtitle=data.get("subtitle", "")[:12],
                    accent_text=data.get("accent_text", "")[:2],
                    cta_text=data.get("cta_text", "")[:8],
                )
        except Exception as e:
            logger.warning(f"解析封面文字失败: {e}")

        # 解析失败，返回默认值
        return CoverText(
            main_title="",
            subtitle="",
            accent_text="",
            cta_text="",
        )

    def _get_default_cover(self, concept: str, title: str) -> CoverText:
        """获取默认封面文字."""
        # 从标题提取关键词
        main_title = concept[:4] if len(concept) > 4 else concept

        # 从标题提取副标题
        if "？" in title:
            subtitle = title.split("？")[0][:10]
        elif "!" in title:
            subtitle = title.split("!")[0][:10]
        else:
            subtitle = title[:10]

        return CoverText(
            main_title=main_title,
            subtitle=subtitle,
            accent_text="",
            cta_text="关注我了解更多",
        )

    def format_for_design(self, cover_text: CoverText) -> dict[str, Any]:
        """格式化为设计稿数据.

        Args:
            cover_text: 封面文字对象

        Returns:
            设计稿数据
        """
        return {
            "main_title": {
                "text": cover_text.main_title,
                "position": {"x": 540, "y": 600},  # 9:16视频，居中偏上
                "font_size": 120,
                "font_weight": "bold",
                "color": "#FFFFFF",
                "shadow": True,
                "stroke": True,
                "stroke_color": "#000000",
                "stroke_width": 3,
            },
            "subtitle": {
                "text": cover_text.subtitle,
                "position": {"x": 540, "y": 900},
                "font_size": 60,
                "font_weight": "normal",
                "color": "#FFFF00",
                "shadow": True,
            },
            "accent_text": (
                {
                    "text": cover_text.accent_text,
                    "position": {"x": 540, "y": 750},
                    "font_size": 80,
                    "font_weight": "bold",
                    "color": "#FF0000",
                    "animation": "pulse",
                }
                if cover_text.accent_text
                else None
            ),
            "cta_text": (
                {
                    "text": cover_text.cta_text,
                    "position": {"x": 540, "y": 1700},
                    "font_size": 40,
                    "font_weight": "normal",
                    "color": "#CCCCCC",
                }
                if cover_text.cta_text
                else None
            ),
        }

    def generate_style_variations(
        self, cover_text: CoverText, count: int = 3
    ) -> list[dict[str, Any]]:
        """生成封面风格变体.

        Args:
            cover_text: 封面文字对象
            count: 变体数量

        Returns:
            风格变体列表
        """
        styles = [
            {
                "name": "爆款风",
                "background": {
                    "type": "gradient",
                    "colors": ["#FF6B6B", "#4ECDC4"],
                    "direction": "diagonal",
                },
                "main_title": {"font": "SourceHanSansSC-Bold", "color": "#FFFFFF"},
                "effects": ["glow", "shadow"],
            },
            {
                "name": "学术风",
                "background": {
                    "type": "solid",
                    "color": "#2C3E50",
                },
                "main_title": {"font": "SourceHanSansSC-Regular", "color": "#ECF0F1"},
                "effects": ["clean"],
            },
            {
                "name": "活力风",
                "background": {
                    "type": "pattern",
                    "pattern": "geometric",
                    "color1": "#3498DB",
                    "color2": "#E74C3C",
                },
                "main_title": {"font": "SourceHanSansSC-Heavy", "color": "#FFFFFF"},
                "effects": ["bounce", "shadow"],
            },
        ]

        return styles[:count]


__all__ = ["CoverGenerator", "CoverText"]
