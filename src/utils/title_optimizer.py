"""Title optimizer for Douyin videos."""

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
class TitleSuggestion:
    """标题建议."""

    title: str
    category: str  # 标题类型：疑问型/感叹型/数字型/痛点型
    score: float  # 预估得分（0-100）
    reason: str  # 推荐理由


class TitleOptimizer:
    """标题优化器 - 优化抖音视频标题."""

    def __init__(self, cache_enabled: bool = True):
        """初始化标题优化器.

        Args:
            cache_enabled: 是否启用缓存
        """
        self.settings = get_settings()
        self.cache_enabled = cache_enabled
        self.cache_dir = Path(self.settings.cache.analysis_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def optimize(
        self,
        original_title: str,
        concept: str,
        target_audience: str,
        count: int = 5,
        use_cache: bool = True,
    ) -> list[TitleSuggestion]:
        """优化标题.

        Args:
            original_title: 原始标题
            concept: 核心概念
            target_audience: 目标受众
            count: 生成建议数量
            use_cache: 是否使用缓存

        Returns:
            标题建议列表
        """
        cache_key = self._get_cache_key(original_title, concept, target_audience, count)

        if use_cache and self.cache_enabled:
            cached = self._load_from_cache(cache_key)
            if cached:
                logger.info(f"标题优化缓存命中: {cache_key}")
                return [TitleSuggestion(**item) for item in cached]

        # 生成标题建议
        suggestions = self._generate_suggestions(
            original_title, concept, target_audience, count
        )

        # 保存缓存
        if self.cache_enabled:
            self._save_to_cache(cache_key, suggestions)

        return suggestions

    def _get_cache_key(
        self, original_title: str, concept: str, target_audience: str, count: int
    ) -> str:
        """生成缓存键."""
        content_str = f"{original_title}|{concept}|{target_audience}|{count}"
        return hashlib.md5(content_str.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> list[dict[str, Any]] | None:
        """从缓存加载."""
        cache_file = self.cache_dir / f"titles_{cache_key}.json"

        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data
            except Exception as e:
                logger.warning(f"加载缓存失败: {e}")

        return None

    def _save_to_cache(self, cache_key: str, suggestions: list[TitleSuggestion]) -> None:
        """保存到缓存."""
        cache_file = self.cache_dir / f"titles_{cache_key}.json"

        try:
            data = [
                {
                    "title": s.title,
                    "category": s.category,
                    "score": s.score,
                    "reason": s.reason,
                }
                for s in suggestions
            ]
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"保存缓存失败: {e}")

    def _generate_suggestions(
        self, original_title: str, concept: str, target_audience: str, count: int
    ) -> list[TitleSuggestion]:
        """调用LLM生成标题建议."""
        prompt = self._build_prompt(original_title, concept, target_audience, count)

        try:
            response = Generation.call(
                model=self.settings.bailian.llm_model,
                prompt=prompt,
                max_tokens=1000,
                temperature=0.8,
                api_key=self.settings.bailian.api_key,
            )

            if response.status_code == 200:
                result_text = response.output.text
                suggestions = self._parse_suggestions(result_text)
                return suggestions[:count]
            else:
                logger.error(f"LLM调用失败: {response.message}")
                return self._get_default_suggestions(original_title, count)

        except Exception as e:
            logger.error(f"生成标题建议失败: {e}")
            return self._get_default_suggestions(original_title, count)

    def _build_prompt(
        self, original_title: str, concept: str, target_audience: str, count: int
    ) -> str:
        """构建提示词."""
        return f"""你是一位抖音标题优化专家。请为以下教育视频优化标题，生成{count}个爆款标题建议。

【原始标题】
{original_title}

【核心概念】
{concept}

【目标受众】
{target_audience}

【抖音爆款标题特点】
1. 制造悬念，激发好奇
2. 直击痛点，引发共鸣
3. 数字化表达，更有冲击力
4. 使用疑问句、感叹句
5. 控制在15-25字之间
6. 包含关键词，便于搜索

【标题类型】
1. 疑问型：提出问题，引发思考
   例："为什么你总是学不会？"
   例："到底是什么在毁掉你的专注力？"

2. 感叹型：强调后果，制造紧迫感
   例："这个习惯正在毁掉你的大脑！"
   例："再不看就晚了！"

3. 数字型：用数字量化，更有说服力
   例："3个方法让你效率翻倍"
   例："90%的人都不知道的学习误区"

4. 痛点型：直接点出痛点
   例："学不进去？可能是方法错了"
   例："总是在无效努力？"

【输出格式】
请按以下JSON格式输出：
[
  {{
    "title": "优化后的标题",
    "category": "疑问型/感叹型/数字型/痛点型",
    "score": 85,
    "reason": "推荐理由"
  }}
]

【评分标准】
- 吸引力（30分）：是否抓眼球
- 相关性（25分）：是否与内容相关
- 传播性（25分）：是否易传播
- 完整性（20分）：是否信息完整

请生成{count}个标题建议（只返回JSON）："""

    def _parse_suggestions(self, text: str) -> list[TitleSuggestion]:
        """解析标题建议."""
        try:
            # 尝试解析JSON数组
            import re

            json_match = re.search(r"\[.*\]", text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                data = json.loads(json_str)

                suggestions = []
                for item in data:
                    suggestions.append(
                        TitleSuggestion(
                            title=item.get("title", ""),
                            category=item.get("category", "其他"),
                            score=float(item.get("score", 70)),
                            reason=item.get("reason", ""),
                        )
                    )

                return suggestions
        except Exception as e:
            logger.warning(f"解析标题建议失败: {e}")

        return []

    def _get_default_suggestions(
        self, original_title: str, count: int
    ) -> list[TitleSuggestion]:
        """获取默认建议."""
        suggestions = [
            TitleSuggestion(
                title=original_title,
                category="原标题",
                score=60.0,
                reason="原始标题",
            )
        ]

        # 生成简单的变体
        if "？" not in original_title:
            suggestions.append(
                TitleSuggestion(
                    title=f"为什么{original_title[:10]}？",
                    category="疑问型",
                    score=70.0,
                    reason="添加疑问词增加吸引力",
                )
            )

        suggestions.append(
            TitleSuggestion(
                title=f"必看！{original_title[:12]}",
                category="感叹型",
                score=65.0,
                reason="添加感叹词增加紧迫感",
            )
        )

        return suggestions[:count]

    def analyze_title(self, title: str) -> dict[str, Any]:
        """分析标题质量.

        Args:
            title: 标题文本

        Returns:
            分析结果
        """
        # 计算得分
        score = 0.0
        feedback = []

        # 长度检查
        length = len(title)
        if 15 <= length <= 25:
            score += 20
            feedback.append("✅ 长度适中")
        elif length < 15:
            score += 10
            feedback.append("⚠️ 标题较短，建议增加细节")
        else:
            score += 15
            feedback.append("⚠️ 标题较长，可能被截断")

        # 疑问句加分
        if "？" in title or "为什么" in title or "怎么" in title:
            score += 25
            feedback.append("✅ 使用疑问句，引发好奇")

        # 感叹号加分
        if "！" in title:
            score += 15
            feedback.append("✅ 使用感叹句，有冲击力")

        # 数字加分
        import re

        if re.search(r"\d+", title):
            score += 20
            feedback.append("✅ 包含数字，更有说服力")

        # 关键词检查
        keywords = ["必看", "秘密", "真相", "误区", "方法", "技巧", "提升"]
        if any(kw in title for kw in keywords):
            score += 10
            feedback.append("✅ 包含吸引关键词")

        # 二次提问检查（增强互动）
        if title.count("？") >= 2:
            score += 5
            feedback.append("✅ 多次提问增强互动")

        return {
            "title": title,
            "score": score,
            "max_score": 100,
            "feedback": feedback,
            "suggestions": self._get_improvement_suggestions(title),
        }

    def _get_improvement_suggestions(self, title: str) -> list[str]:
        """获取改进建议."""
        suggestions = []

        if "？" not in title:
            suggestions.append("尝试改写成疑问句")

        if len(title) < 15:
            suggestions.append("标题较短，可以增加更多细节")

        if len(title) > 25:
            suggestions.append("标题较长，建议精简到25字以内")

        import re

        if not re.search(r"\d+", title):
            suggestions.append("可以加入具体数字增加说服力")

        return suggestions


__all__ = ["TitleOptimizer", "TitleSuggestion"]
