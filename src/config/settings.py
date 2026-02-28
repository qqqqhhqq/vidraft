"""Configuration management module."""

import os
from pathlib import Path
from typing import Any, Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field


class BailianConfig(BaseModel):
    """百炼平台配置."""

    api_key: str
    llm_model: str = "qwen-max"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 2000
    video_model: str = "wan2.6-i2v-flash"
    video_base_url: str = "https://dashscope.aliyuncs.com/api/v1/services/aigc/video-generation"
    image_model: str = "wan2.6-t2i"
    image_base_url: str = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
    max_concurrent: int = 5
    timeout: int = 600
    audio_model: str = "sambert-zhichu-v1"
    default_voice: str = "zhixiaobai"


class VolcengineConfig(BaseModel):
    """火山方舟平台配置."""

    api_key: str
    llm_model: str = "doubao-seed-2-0-pro-260215"  # 多模态LLM，支持图像+文本
    llm_temperature: float = 0.7
    llm_max_tokens: int = 4000
    video_model: str = "doubao-seedance-1-5-pro-251215"
    image_model: str = "doubao-seedream-5-0-260128"
    base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    max_concurrent: int = 5
    timeout: int = 600
    watermark: bool = True

    # TTS配置
    tts_app_id: str = ""
    tts_access_token: str = ""
    tts_secret_key: str = ""
    tts_cluster: str = "volcano_tts"
    tts_default_voice: str = "zh_female_qingxin"  # 默认音色


class VideoConfig(BaseModel):
    """视频配置."""

    aspect_ratio: str = "9:16"
    resolution: str = "720P"
    fps: int = 30
    style: str = "douyin_viral"
    default_duration: int = 60
    use_generated_audio: bool = True  # 使用视频生成的音频（Seedance音画同步）


class DouyinOutputSpecs(BaseModel):
    """抖音输出规格."""

    resolution: str = "1080x1920"
    codec: str = "libx264"
    preset: str = "medium"
    crf: int = 23
    audio_codec: str = "aac"
    audio_bitrate: str = "128k"
    format: str = "mp4"
    movflags: str = "+faststart"


class DouyinConfig(BaseModel):
    """抖音配置."""

    output_specs: DouyinOutputSpecs = Field(default_factory=DouyinOutputSpecs)
    shot_rules: dict[str, float] = Field(
        default_factory=lambda: {
            "min_duration": 2.0,
            "max_duration": 5.0,
            "optimal_duration": 3.0,
            "transition_time": 0.3,
        }
    )
    script_structure: dict[str, int] = Field(
        default_factory=lambda: {
            "hook_duration": 3,
            "pain_duration": 7,
            "concept_duration": 15,
            "example_duration": 10,
            "summary_duration": 7,
            "cta_duration": 3,
        }
    )


class OutputConfig(BaseModel):
    """输出配置."""

    base_dir: str = "./outputs"
    videos_dir: str = "./outputs/videos"
    clips_dir: str = "./outputs/clips"
    metadata_dir: str = "./outputs/metadata"
    keep_intermediate: bool = False
    format: str = "mp4"


class CacheConfig(BaseModel):
    """缓存配置."""

    enabled: bool = True
    dir: str = "./cache"
    analysis_dir: str = "./cache/analysis"
    scripts_dir: str = "./cache/scripts"
    storyboards_dir: str = "./cache/storyboards"
    clips_dir: str = "./cache/clips"
    audio_dir: str = "./cache/audio"
    images_dir: str = "./cache/images"
    quality_evaluations_dir: str = "./cache/quality_evaluations"
    max_size_gb: int = 10
    ttl_days: int = 7


class LoggingConfig(BaseModel):
    """日志配置."""

    level: str = "INFO"
    file: str = "./vidraft.log"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


class PerformanceConfig(BaseModel):
    """性能配置."""

    max_concurrent_requests: int = 5
    chunk_size: int = 5
    enable_streaming: bool = True


class ErrorHandlingConfig(BaseModel):
    """错误处理配置."""

    max_retries: int = 3
    retry_delay: int = 2
    fallback_to_image: bool = True


class QualityEvaluationConfig(BaseModel):
    """质量评估配置."""

    enabled: bool = True
    threshold: float = 85.0
    cache_enabled: bool = True
    veto_rules_enabled: bool = True

    class VetoRules(BaseModel):
        """一票否决规则."""

        visual_coherence: float = 40.0
        narrative_completeness: float = 50.0
        generative_risk: float = 30.0

    class DimensionWeights(BaseModel):
        """维度权重."""

        visual_coherence: float = 0.25
        transition_smoothness: float = 0.20
        narrative_completeness: float = 0.20
        generative_risk: float = 0.20
        visual_complexity_index: float = 0.10
        prompt_convertibility: float = 0.05

    veto_rules: VetoRules = Field(default_factory=VetoRules)
    dimension_weights: DimensionWeights = Field(default_factory=DimensionWeights)


class Settings(BaseModel):
    """应用配置."""

    bailian: BailianConfig
    volcengine: VolcengineConfig
    api_provider: str = "volcengine"  # "bailian" or "volcengine" (用于视频/图像)
    llm_provider: str = "bailian"  # LLM提供商: "bailian" or "volcengine"
    video: VideoConfig = Field(default_factory=VideoConfig)
    douyin: DouyinConfig = Field(default_factory=DouyinConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    performance: PerformanceConfig = Field(default_factory=PerformanceConfig)
    error_handling: ErrorHandlingConfig = Field(default_factory=ErrorHandlingConfig)
    quality_evaluation: QualityEvaluationConfig = Field(default_factory=QualityEvaluationConfig)

    @classmethod
    def load_from_yaml(cls, config_path: Optional[str] = None) -> "Settings":
        """从YAML文件加载配置."""
        # 加载环境变量
        load_dotenv()

        # 默认配置文件路径
        if config_path is None:
            config_path = os.getenv("VIDRAFT_CONFIG", "config.yaml")

        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")

        with open(config_file, encoding="utf-8") as f:
            config_data = yaml.safe_load(f)

        # 展开环境变量
        config_data = cls._expand_env_vars(config_data)

        # 创建配置对象
        return cls(**config_data)

    @staticmethod
    def _expand_env_vars(data: Any) -> Any:
        """递归展开环境变量."""
        if isinstance(data, str):
            # 处理 ${VAR} 格式的环境变量
            if data.startswith("${") and data.endswith("}"):
                var_name = data[2:-1]
                return os.getenv(var_name, data)
            return os.path.expandvars(data)
        elif isinstance(data, dict):
            return {k: Settings._expand_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [Settings._expand_env_vars(item) for item in data]
        return data

    def ensure_directories(self) -> None:
        """确保所有必要的目录存在."""
        dirs = [
            self.output.base_dir,
            self.output.videos_dir,
            self.output.clips_dir,
            self.output.metadata_dir,
        ]

        if self.cache.enabled:
            dirs.extend([
                self.cache.dir,
                self.cache.analysis_dir,
                self.cache.scripts_dir,
                self.cache.storyboards_dir,
                self.cache.clips_dir,
                self.cache.audio_dir,
                self.cache.quality_evaluations_dir,  # 质量评估缓存目录
            ])

        for dir_path in dirs:
            Path(dir_path).mkdir(parents=True, exist_ok=True)


# 全局配置实例
_settings: Optional[Settings] = None


def get_settings(config_path: Optional[str] = None) -> Settings:
    """获取配置单例."""
    global _settings
    if _settings is None:
        _settings = Settings.load_from_yaml(config_path)
        _settings.ensure_directories()
    return _settings


def reload_settings(config_path: Optional[str] = None) -> Settings:
    """重新加载配置."""
    global _settings
    _settings = Settings.load_from_yaml(config_path)
    _settings.ensure_directories()
    return _settings
