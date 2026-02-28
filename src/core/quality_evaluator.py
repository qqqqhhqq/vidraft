"""Storyboard quality evaluator module for AI video generation risk assessment."""

import hashlib
import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from src.config import get_settings
from src.generators.llm_client import UnifiedLLMClient, LLMError
from src.models import Storyboard
from src.models.quality import DimensionScore, QualityReport
from src.utils.json_parser import parse_llm_json

logger = logging.getLogger(__name__)


class QualityEvaluationError(Exception):
    """质量评估错误."""

    pass


class StoryboardQualityEvaluator:
    """分镜头质量评估器 - 评估AI视频生成质量风险."""

    # 抽象概念关键词（难以可视化）
    ABSTRACT_CONCEPTS = [
        "认知失调",
        "民主",
        "正义",
        "自由",
        "真理",
        "意识",
        "潜意识",
        "动机",
        "信念",
        "价值观",
        "文化",
        "社会",
        "系统",
        "结构",
        "功能",
        "机制",
        "原理",
        "概念",
        "理论",
        "假设",
        "推断",
        "逻辑",
        "思维",
        "情感",
        "关系",
        "影响",
    ]

    def __init__(
        self,
        api_key: Optional[str] = None,
        cache_enabled: Optional[bool] = None,
    ):
        """初始化质量评估器.

        Args:
            api_key: API密钥，默认从配置读取
            cache_enabled: 是否启用缓存，默认从配置读取
        """
        self.settings = get_settings()
        self.quality_config = self.settings.quality_evaluation

        self.cache_enabled = (
            cache_enabled
            if cache_enabled is not None
            else self.quality_config.cache_enabled
        )
        self.cache_dir = Path(self.settings.cache.quality_evaluations_dir)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        # 使用统一的LLM客户端
        self.llm_client = UnifiedLLMClient(api_key=api_key)

    def _get_cache_key(self, storyboard_id: str, script_id: str) -> str:
        """生成缓存键."""
        content = f"{storyboard_id}_{script_id}"
        return hashlib.md5(content.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """从缓存加载评估结果."""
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

    def _save_to_cache(self, cache_key: str, report: Dict[str, Any]) -> None:
        """保存评估结果到缓存."""
        if not self.cache_enabled:
            return

        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"缓存保存失败: {e}")

    def _load_prompt_template(self) -> str:
        """加载提示词模板."""
        prompt_file = (
            Path(__file__).parent.parent.parent / "prompts" / "quality_evaluation.txt"
        )

        if not prompt_file.exists():
            raise QualityEvaluationError(f"提示词模板不存在: {prompt_file}")

        with open(prompt_file, encoding="utf-8") as f:
            template = f.read()
            logger.info(f"提示词模板加载成功，长度: {len(template)} 字符")
            return template

    def evaluate(
        self,
        storyboard: Storyboard,
        script: Any,
        use_cache: bool = True,
    ) -> QualityReport:
        """执行完整质量评估.

        Args:
            storyboard: 分镜头对象
            script: 文案对象
            use_cache: 是否使用缓存

        Returns:
            质量评估报告

        Raises:
            QualityEvaluationError: 评估失败
        """
        if not self.quality_config.enabled:
            logger.info("质量评估已禁用，返回默认通过报告")
            return self._create_default_pass_report(storyboard, script)

        storyboard_id = storyboard.storyboard_id
        script_id = script.script_id

        logger.info(f"开始质量评估: storyboard={storyboard_id}, script={script_id}")

        # 1. 检查缓存
        if use_cache:
            cache_key = self._get_cache_key(storyboard_id, script_id)
            cached = self._load_from_cache(cache_key)
            if cached:
                logger.info("从缓存加载质量评估报告")
                return QualityReport.model_validate(cached)

        try:
            # 2. LLM评估维度（需要语义理解）
            llm_dimensions = self._evaluate_with_llm(storyboard, script)

            # 3. 规则评估维度（可计算）
            rule_dimensions = self._evaluate_with_rules(storyboard, script)

            # 4. 合并评分
            all_dimensions = {**llm_dimensions, **rule_dimensions}

            # 5. 计算总分（加权）
            total_score = self._calculate_total_score(all_dimensions)

            # 6. 检查一票否决
            critical_issues = self._check_veto_rules(all_dimensions)

            # 7. 判断是否继续（85分阈值）
            should_proceed = (
                total_score >= self.quality_config.threshold
                and len(critical_issues) == 0
            )

            # 8. 生成改进建议
            improvement_suggestions = self._collect_improvement_suggestions(
                all_dimensions
            )

            # 9. 计算视觉复杂度指数和提示词可转换性
            visual_complexity_index = self._calculate_visual_complexity_index(
                storyboard
            )
            prompt_convertibility = self._evaluate_prompt_convertibility(storyboard)

            # 10. 生成评估详情
            evaluation_details = self._generate_evaluation_details(
                storyboard, all_dimensions
            )

            # 11. 生成报告
            report = QualityReport(
                storyboard_id=storyboard_id,
                script_id=script_id,
                total_score=total_score,
                dimensions=all_dimensions,
                visual_complexity_index=visual_complexity_index,
                prompt_convertibility=prompt_convertibility,
                should_proceed=should_proceed,
                critical_issues=critical_issues,
                improvement_suggestions=improvement_suggestions,
                evaluation_details=evaluation_details,
            )

            # 12. 保存缓存
            if use_cache:
                self._save_to_cache(cache_key, report.model_dump())

            logger.info(
                f"质量评估完成: 总分={total_score:.2f}, "
                f"是否继续={should_proceed}, 关键问题={len(critical_issues)}个"
            )

            return report

        except LLMError as e:
            logger.error(f"LLM评估失败: {e}")
            raise QualityEvaluationError(f"LLM评估失败: {e}")
        except Exception as e:
            logger.error(f"质量评估失败: {e}")
            raise QualityEvaluationError(f"质量评估失败: {e}")

    def _evaluate_with_llm(
        self, storyboard: Storyboard, script: Any
    ) -> Dict[str, DimensionScore]:
        """使用LLM评估需要语义理解的维度.

        Args:
            storyboard: 分镜头对象
            script: 文案对象

        Returns:
            LLM评估的维度评分
        """
        # 构建提示词
        prompt_template = self._load_prompt_template()

        # 构建storyboard数据
        storyboard_data = {
            "storyboard_id": storyboard.storyboard_id,
            "total_shots": storyboard.total_shots,
            "aspect_ratio": storyboard.aspect_ratio,
            "shots": [
                {
                    "shot_id": s.shot_id,
                    "sequence": s.sequence,
                    "visual_prompt": s.visual_prompt,
                    "video_prompt": s.video_prompt,
                    "audio_text": s.audio_text[:100] if s.audio_text else "",
                    "duration": s.duration,
                    "shot_type": s.shot_type.value,
                }
                for s in storyboard.shots
            ],
            "total_duration": storyboard.total_duration,
        }

        # 构建script数据
        script_data = {
            "script_id": script.script_id,
            "title": script.title,
            "total_duration": script.total_duration,
            "word_count": script.word_count,
            "sections": [
                {
                    "section_id": s.section_id,
                    "type": s.type.value,
                    "content": s.content,
                    "duration": s.duration,
                    "visual_cue": s.visual_cue,
                }
                for s in script.sections
            ],
        }

        prompt = prompt_template.format(
            storyboard_data=json.dumps(storyboard_data, ensure_ascii=False, indent=2),
            script_data=json.dumps(script_data, ensure_ascii=False, indent=2),
        )

        # 调用LLM
        logger.info("调用LLM进行质量评估...")
        response = self.llm_client.call(prompt)
        logger.info(f"LLM响应长度: {len(response)} 字符")

        # 解析响应
        result = parse_llm_json(response)

        # 提取维度评分
        dimensions = {}
        llm_result = result.get("dimensions", {})

        # LLM评估的维度
        llm_dims = [
            "visual_coherence",
            "transition_smoothness",
            "narrative_completeness",
            "generative_risk",
        ]

        weights = self.quality_config.dimension_weights

        for dim_name in llm_dims:
            if dim_name in llm_result:
                dim_data = llm_result[dim_name]
                dimensions[dim_name] = DimensionScore(
                    dimension_name=dim_name,
                    score=float(dim_data.get("score", 70.0)),
                    weight=getattr(weights, dim_name, 0.2),
                    issues=dim_data.get("issues", []),
                    suggestions=dim_data.get("suggestions", []),
                )
            else:
                logger.warning(f"LLM未返回维度 {dim_name} 的评分，使用默认值")
                dimensions[dim_name] = DimensionScore(
                    dimension_name=dim_name,
                    score=70.0,
                    weight=getattr(weights, dim_name, 0.2),
                    issues=[],
                    suggestions=[],
                )

        # 提取全局改进建议
        self.global_suggestions = result.get("improvement_suggestions", [])

        return dimensions

    def _evaluate_with_rules(
        self, storyboard: Storyboard, script: Any
    ) -> Dict[str, DimensionScore]:
        """使用规则引擎评估可计算的维度.

        Args:
            storyboard: 分镜头对象
            script: 文案对象

        Returns:
            规则评估的维度评分
        """
        dimensions = {}
        weights = self.quality_config.dimension_weights

        # visual_complexity_index
        complexity_score = self._calculate_visual_complexity_index(storyboard)
        dimensions["visual_complexity_index"] = DimensionScore(
            dimension_name="visual_complexity_index",
            score=complexity_score,
            weight=weights.visual_complexity_index,
            issues=[],
            suggestions=[],
        )

        # prompt_convertibility (转换为分数: A=95, B=75, C=50)
        convertibility = self._evaluate_prompt_convertibility(storyboard)
        convertibility_score = {"A": 95.0, "B": 75.0, "C": 50.0}.get(convertibility, 75.0)
        dimensions["prompt_convertibility"] = DimensionScore(
            dimension_name="prompt_convertibility",
            score=convertibility_score,
            weight=weights.prompt_convertibility,
            issues=[],
            suggestions=[],
        )

        return dimensions

    def _calculate_total_score(self, dimensions: Dict[str, DimensionScore]) -> float:
        """计算加权总分.

        Args:
            dimensions: 各维度评分

        Returns:
            总分 (0-100)
        """
        total = sum(dim.score * dim.weight for dim in dimensions.values())
        return round(total, 2)

    def _check_veto_rules(self, dimensions: Dict[str, DimensionScore]) -> list[str]:
        """检查一票否决规则.

        Args:
            dimensions: 各维度评分

        Returns:
            关键问题列表
        """
        if not self.quality_config.veto_rules_enabled:
            return []

        critical_issues = []
        veto_rules = self.quality_config.veto_rules

        # 检查各个维度的阈值
        if (
            dimensions["visual_coherence"].score
            < veto_rules.visual_coherence
        ):
            critical_issues.append(
                f"视觉连贯性得分{dimensions['visual_coherence'].score:.1f}低于阈值{veto_rules.visual_coherence}"
            )

        if (
            dimensions["narrative_completeness"].score
            < veto_rules.narrative_completeness
        ):
            critical_issues.append(
                f"叙事完整性得分{dimensions['narrative_completeness'].score:.1f}低于阈值{veto_rules.narrative_completeness}"
            )

        if dimensions["generative_risk"].score < veto_rules.generative_risk:
            critical_issues.append(
                f"生成风险得分{dimensions['generative_risk'].score:.1f}低于阈值{veto_rules.generative_risk}"
            )

        return critical_issues

    def _collect_improvement_suggestions(
        self, dimensions: Dict[str, DimensionScore]
    ) -> list[str]:
        """收集改进建议.

        Args:
            dimensions: 各维度评分

        Returns:
            改进建议列表
        """
        suggestions = []

        # 收集各维度的建议
        for dim in dimensions.values():
            if dim.score < 70:  # 低于70分的维度
                suggestions.extend(dim.suggestions)

        # 添加全局建议
        if hasattr(self, "global_suggestions"):
            suggestions.extend(self.global_suggestions)

        # 去重
        unique_suggestions = list(dict.fromkeys(suggestions))

        return unique_suggestions

    def _calculate_visual_complexity_index(self, storyboard: Storyboard) -> float:
        """计算视觉复杂度指数.

        Args:
            storyboard: 分镜头对象

        Returns:
            复杂度指数 (0-100)
        """
        total_elements = 0
        total_shots = len(storyboard.shots)

        for shot in storyboard.shots:
            # 统计visual_prompt中的视觉元素
            elements = self._count_visual_elements(shot.visual_prompt)
            total_elements += elements

        # 计算平均元素数量
        avg_elements = total_elements / total_shots if total_shots > 0 else 0

        # 转换为0-100的分数
        # 1-2个元素 = 0-30分（低复杂度）
        # 2-3个元素 = 31-60分（中复杂度）
        # 4+个元素 = 61-100分（高复杂度）
        if avg_elements <= 2:
            complexity_index = avg_elements * 15  # 0-30
        elif avg_elements <= 3:
            complexity_index = 30 + (avg_elements - 2) * 30  # 30-60
        else:
            complexity_index = min(100, 60 + (avg_elements - 3) * 20)  # 60-100

        return round(complexity_index, 2)

    def _count_visual_elements(self, prompt: str) -> int:
        """统计提示词中的视觉元素数量.

        Args:
            prompt: 视觉提示词

        Returns:
            视觉元素数量
        """
        # 简单的关键词统计
        # 实际实现可以更复杂，使用NLP技术
        element_keywords = [
            "人",
            "人物",
            "学生",
            "老师",
            "桌子",
            "椅子",
            "黑板",
            "屏幕",
            "手机",
            "电脑",
            "书",
            "笔",
            "房间",
            "教室",
            "背景",
            "文字",
            "字幕",
            "图标",
            "图形",
            "箭头",
        ]

        count = 0
        for keyword in element_keywords:
            if keyword in prompt:
                count += 1

        return min(count, 5)  # 最多5个元素

    def _evaluate_prompt_convertibility(self, storyboard: Storyboard) -> str:
        """评估提示词可转换性.

        Args:
            storyboard: 分镜头对象

        Returns:
            可转换性等级 (A/B/C)
        """
        total_shots = len(storyboard.shots)
        good_shots = 0
        fair_shots = 0

        for shot in storyboard.shots:
            prompt = shot.visual_prompt
            length = len(prompt)

            # 评估标准
            # A: 长度适中(50-200字符)，包含具体场景描述
            # B: 长度一般(20-50或200-300)，描述较具体
            # C: 长度过短(<20)或过长(>300)，或描述模糊
            if 50 <= length <= 200:
                # 检查是否包含具体场景关键词
                if any(
                    keyword in prompt
                    for keyword in ["场景", "环境", "背景", "竖屏", "居中"]
                ):
                    good_shots += 1
                else:
                    fair_shots += 1
            elif 20 <= length < 50 or 200 < length <= 300:
                fair_shots += 1
            # 否则不计入

        # 计算比例
        good_ratio = good_shots / total_shots if total_shots > 0 else 0
        fair_ratio = fair_shots / total_shots if total_shots > 0 else 0

        if good_ratio >= 0.7:
            return "A"
        elif good_ratio + fair_ratio >= 0.7:
            return "B"
        else:
            return "C"

    def _generate_evaluation_details(
        self, storyboard: Storyboard, dimensions: Dict[str, DimensionScore]
    ) -> dict:
        """生成评估详情.

        Args:
            storyboard: 分镜头对象
            dimensions: 各维度评分

        Returns:
            评估详情字典
        """
        # 统计复杂度分布
        low_complexity = 0
        medium_complexity = 0
        high_complexity = 0

        for shot in storyboard.shots:
            elements = self._count_visual_elements(shot.visual_prompt)
            if elements <= 2:
                low_complexity += 1
            elif elements <= 3:
                medium_complexity += 1
            else:
                high_complexity += 1

        # 检测抽象概念
        abstract_concepts = set()
        for shot in storyboard.shots:
            for concept in self.ABSTRACT_CONCEPTS:
                if concept in shot.visual_prompt or concept in (shot.audio_text or ""):
                    abstract_concepts.add(concept)

        # 检测信息过载的镜头
        information_overload_shots = []
        for i, shot in enumerate(storyboard.shots):
            elements = self._count_visual_elements(shot.visual_prompt)
            if elements >= 4:
                information_overload_shots.append(i + 1)  # 镜头序号(1-based)

        return {
            "total_shots": storyboard.total_shots,
            "low_complexity_shots": low_complexity,
            "medium_complexity_shots": medium_complexity,
            "high_complexity_shots": high_complexity,
            "abstract_concepts_detected": list(abstract_concepts),
            "information_overload_shots": information_overload_shots,
            "dimension_scores": {
                name: dim.score for name, dim in dimensions.items()
            },
        }

    def _create_default_pass_report(
        self, storyboard: Storyboard, script: Any
    ) -> QualityReport:
        """创建默认通过报告（当质量评估禁用时）.

        Args:
            storyboard: 分镜头对象
            script: 文案对象

        Returns:
            默认通过的质量报告
        """
        # 创建默认的高分维度
        dimensions = {
            "visual_coherence": DimensionScore(
                dimension_name="visual_coherence",
                score=90.0,
                weight=0.25,
                issues=[],
                suggestions=[],
            ),
            "transition_smoothness": DimensionScore(
                dimension_name="transition_smoothness",
                score=90.0,
                weight=0.20,
                issues=[],
                suggestions=[],
            ),
            "narrative_completeness": DimensionScore(
                dimension_name="narrative_completeness",
                score=90.0,
                weight=0.20,
                issues=[],
                suggestions=[],
            ),
            "generative_risk": DimensionScore(
                dimension_name="generative_risk",
                score=90.0,
                weight=0.20,
                issues=[],
                suggestions=[],
            ),
            "visual_complexity_index": DimensionScore(
                dimension_name="visual_complexity_index",
                score=50.0,
                weight=0.10,
                issues=[],
                suggestions=[],
            ),
            "prompt_convertibility": DimensionScore(
                dimension_name="prompt_convertibility",
                score=95.0,
                weight=0.05,
                issues=[],
                suggestions=[],
            ),
        }

        return QualityReport(
            storyboard_id=storyboard.storyboard_id,
            script_id=script.script_id,
            total_score=90.0,
            dimensions=dimensions,
            visual_complexity_index=50.0,
            prompt_convertibility="A",
            should_proceed=True,
            critical_issues=[],
            improvement_suggestions=[],
            evaluation_details={"note": "质量评估已禁用"},
        )


__all__ = ["StoryboardQualityEvaluator", "QualityEvaluationError"]
