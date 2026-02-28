"""Workflow state and orchestration enums."""

from enum import Enum


class WorkflowState(str, Enum):
    """工作流状态枚举."""

    INIT = "initialized"
    ANALYZING = "analyzing_demand"
    SCRIPTING = "generating_script"
    STORYBOARDING = "designing_storyboard"
    EVALUATING_QUALITY = "evaluating_quality"
    REGENERATING_STORYBOARD = "regenerating_storyboard"
    GENERATING_VIDEO = "generating_video_clips"
    GENERATING_AUDIO = "generating_audio"
    ASSEMBLING = "assembling_final_video"
    COMPLETED = "completed"
    FAILED = "failed"
    QUALITY_CHECK_FAILED = "quality_check_failed"
    CANCELLED = "cancelled"


class StageProgress(str, Enum):
    """阶段进度枚举."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


__all__ = ["WorkflowState", "StageProgress"]
