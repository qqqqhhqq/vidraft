"""Quality evaluation models for storyboard assessment."""

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class DimensionScore(BaseModel):
    """单个维度评分.

    Attributes:
        dimension_name: 维度名称
        score: 评分 (0-100)
        weight: 权重 (0-1)
        issues: 问题列表
        suggestions: 改进建议列表
    """

    dimension_name: str
    score: float = Field(ge=0.0, le=100.0, description="评分 (0-100)")
    weight: float = Field(ge=0.0, le=1.0, description="权重 (0-1)")
    issues: List[str] = Field(default_factory=list, description="问题列表")
    suggestions: List[str] = Field(default_factory=list, description="改进建议列表")


class QualityReport(BaseModel):
    """质量评估报告.

    Attributes:
        report_id: 报告ID
        storyboard_id: 分镜头ID
        script_id: 文案ID
        total_score: 总分 (加权计算)
        dimensions: 各维度评分
        visual_complexity_index: 视觉复杂度指数 (0-100)
        prompt_convertibility: 提示词可转换性 ("A"/"B"/"C")
        should_proceed: 是否继续生成视频
        critical_issues: 关键问题（一票否决）
        improvement_suggestions: 改进建议
        evaluation_details: 评估详情
        created_at: 创建时间
    """

    report_id: str = Field(
        default_factory=lambda: f"eval_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    )
    storyboard_id: str
    script_id: str
    total_score: float = Field(ge=0.0, le=100.0, description="总分 (0-100)")
    dimensions: Dict[str, DimensionScore] = Field(description="各维度评分")
    visual_complexity_index: float = Field(
        ge=0.0, le=100.0, default=50.0, description="视觉复杂度指数"
    )
    prompt_convertibility: str = Field(
        default="B",
        description="提示词可转换性 (A=优秀, B=良好, C=需改进)",
    )
    should_proceed: bool = Field(description="是否继续生成视频")
    critical_issues: List[str] = Field(
        default_factory=list, description="关键问题（一票否决）"
    )
    improvement_suggestions: List[str] = Field(
        default_factory=list, description="改进建议"
    )
    evaluation_details: Dict = Field(default_factory=dict, description="评估详情")
    created_at: datetime = Field(default_factory=datetime.now)

    def get_dimension_score(self, dimension_name: str) -> Optional[float]:
        """获取指定维度的评分.

        Args:
            dimension_name: 维度名称

        Returns:
            评分，如果维度不存在则返回None
        """
        dim = self.dimensions.get(dimension_name)
        return dim.score if dim else None

    def get_failed_dimensions(self, threshold: float = 60.0) -> List[str]:
        """获取低于阈值的维度.

        Args:
            threshold: 阈值

        Returns:
            低于阈值的维度名称列表
        """
        return [
            name
            for name, dim in self.dimensions.items()
            if dim.score < threshold
        ]


__all__ = ["DimensionScore", "QualityReport"]
