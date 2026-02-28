"""Data models module."""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

# Import quality models
from src.models.quality import DimensionScore, QualityReport


class ShotType(str, Enum):
    """镜头类型."""

    SCENE = "scene"
    CLOSE_UP = "close_up"
    MEDIUM = "medium_shot"
    WIDE = "wide_shot"
    GRAPHIC = "graphic"
    TEXT = "text_overlay"


class TransitionType(str, Enum):
    """转场类型."""

    CUT = "cut"
    FADE = "fade"
    DISSOLVE = "dissolve"
    SLIDE = "slide"
    ZOOM = "zoom"


class SectionType(str, Enum):
    """文案段落类型."""

    HOOK = "hook"
    PAIN_POINT = "pain_point"
    CONCEPT = "concept"
    EXAMPLE = "example"
    SUMMARY = "summary"
    CTA = "cta"


class Concept(BaseModel):
    """概念定义."""

    name: str
    definition: str
    key_points: List[str]
    difficulty_level: str


class Section(BaseModel):
    """文案段落."""

    section_id: str
    type: SectionType
    content: str
    duration: float
    visual_cue: str
    subtitle_style: str = "normal"


class Script(BaseModel):
    """视频文案."""

    script_id: str = Field(default_factory=lambda: f"script_{datetime.now().strftime('%Y%m%d%H%M%S')}")
    title: str
    total_duration: float
    word_count: int
    sections: List[Section]
    full_text: str
    created_at: datetime = Field(default_factory=datetime.now)


class DouyinMetadata(BaseModel):
    """抖音元数据."""

    suggested_title: str
    description: str
    hashtags: List[str]
    cover_text: str


class DouyinScript(Script):
    """抖音文案."""

    douyin_metadata: Optional[DouyinMetadata] = None


class Transition(BaseModel):
    """转场效果."""

    type: TransitionType
    duration: float
    direction: Optional[str] = None


class SubtitleStyle(BaseModel):
    """字幕样式."""

    text: str
    style: str
    animation: Optional[str] = None


class Shot(BaseModel):
    """镜头定义."""

    shot_id: str
    sequence: int
    visual_prompt: str  # 用于生成首帧图的静态画面描述
    video_prompt: Optional[str] = None  # 用于生成视频的动态动作描述（可选，默认使用visual_prompt）
    audio_text: str
    duration: float
    shot_type: ShotType
    camera: str
    transition: Transition
    style_tags: List[str]
    subtitle: Optional[SubtitleStyle] = None


class Storyboard(BaseModel):
    """分镜头脚本."""

    storyboard_id: str = Field(
        default_factory=lambda: f"storyboard_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    )
    script_id: str
    total_shots: int
    aspect_ratio: str = "9:16"
    shots: List[Shot]
    total_duration: float
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)


class VideoConfig(BaseModel):
    """视频配置."""

    aspect_ratio: str = "9:16"
    resolution: str = "720P"
    fps: int = 30
    style: str = "douyin_viral"
    voice: str = "zhixiaobai"


class GenerationRequest(BaseModel):
    """生成请求."""

    request_id: str = Field(default_factory=lambda: f"req_{datetime.now().strftime('%Y%m%d%H%M%S')}")
    concept: str
    duration: int
    style: str
    audience: str
    platform: str = "douyin"
    created_at: datetime = Field(default_factory=datetime.now)


class GenerationResult(BaseModel):
    """生成结果."""

    request_id: str
    status: str
    output_path: Optional[str] = None
    error_message: Optional[str] = None
    metadata: dict = Field(default_factory=dict)


__all__ = [
    "ShotType",
    "TransitionType",
    "SectionType",
    "Concept",
    "Section",
    "Script",
    "DouyinMetadata",
    "DouyinScript",
    "Transition",
    "SubtitleStyle",
    "Shot",
    "Storyboard",
    "VideoConfig",
    "GenerationRequest",
    "GenerationResult",
    "DimensionScore",
    "QualityReport",
]
