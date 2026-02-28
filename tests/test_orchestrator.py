"""Test suite for workflow orchestrator module."""

import pytest
from unittest.mock import AsyncMock, Mock, patch, MagicMock

from src.core.orchestrator import WorkflowOrchestrator


class TestWorkflowOrchestrator:
    """Test workflow orchestrator."""

    @patch("src.core.orchestrator.get_settings")
    def test_init(self, mock_settings):
        """Test initialization."""
        mock_config = Mock()
        mock_config.bailian.api_key = "test_key"
        mock_config.bailian.llm_model = "qwen-max"
        mock_config.bailian.video_model = "wan2.6-i2v-flash"
        mock_config.bailian.audio_model = "sambert-zhichu-v1"
        mock_config.bailian.default_voice = "zhixiaobai"
        mock_config.bailian.max_concurrent = 5
        mock_config.bailian.timeout = 600
        mock_config.douyin.output_specs = Mock(
            resolution="1080x1920",
            codec="libx264",
            preset="medium",
            crf=23,
            audio_codec="aac",
            audio_bitrate="128k",
            format="mp4",
            movflags="+faststart",
        )
        mock_config.douyin.subtitle_styles = {}
        mock_config.douyin.shot_rules = {}
        mock_config.douyin.script_structure = {}
        mock_config.output.base_dir = "./outputs"
        mock_config.output.videos_dir = "./outputs/videos"
        mock_config.output.clips_dir = "./outputs/clips"
        mock_config.output.metadata_dir = "./outputs/metadata"
        mock_config.output.keep_intermediate = False
        mock_config.output.format = "mp4"
        mock_config.cache.enabled = True
        mock_config.cache.clips_dir = "./cache/clips"
        mock_config.cache.audio_dir = "./cache/audio"
        mock_config.cache.analysis_dir = "./cache/analysis"
        mock_config.cache.scripts_dir = "./cache/scripts"
        mock_config.cache.storyboards_dir = "./cache/storyboards"

        mock_settings.return_value = mock_config

        orchestrator = WorkflowOrchestrator()

        assert orchestrator is not None
        assert orchestrator.request_id is None
        assert orchestrator.current_state.value == "initialized"

    @patch("src.core.orchestrator.get_settings")
    def test_stage_analysis_mock(self, mock_settings):
        """Test analysis stage."""
        # Setup mock config
        mock_config = Mock()
        mock_config.bailian.api_key = "test_key"
        mock_config.bailian.llm_model = "qwen-max"
        mock_config.bailian.video_model = "wan2.6-i2v-flash"
        mock_config.bailian.audio_model = "sambert-zhichu-v1"
        mock_config.bailian.default_voice = "zhixiaobai"
        mock_config.bailian.max_concurrent = 5
        mock_config.bailian.timeout = 600
        mock_config.douyin.output_specs = Mock()
        mock_config.douyin.subtitle_styles = {}
        mock_config.douyin.shot_rules = {}
        mock_config.douyin.script_structure = {}
        mock_config.output.base_dir = "./outputs"
        mock_config.output.videos_dir = "./outputs/videos"
        mock_config.output.clips_dir = "./outputs/clips"
        mock_config.output.metadata_dir = "./outputs/metadata"
        mock_config.output.keep_intermediate = False
        mock_config.output.format = "mp4"
        mock_config.cache.enabled = True
        mock_config.cache.clips_dir = "./cache/clips"
        mock_config.cache.audio_dir = "./cache/audio"
        mock_config.cache.analysis_dir = "./cache/analysis"
        mock_config.cache.scripts_dir = "./cache/scripts"
        mock_config.cache.storyboards_dir = "./cache/storyboards"

        mock_settings.return_value = mock_config

        orchestrator = WorkflowOrchestrator()

        # Test that stage_analysis method exists and can be called
        assert hasattr(orchestrator, "_stage_analysis")
        assert callable(orchestrator._stage_analysis)

    @patch("src.core.orchestrator.get_settings")
    def test_workflow_state_transitions(self, mock_settings):
        """Test workflow state transitions."""
        # Setup mock config
        mock_config = Mock()
        mock_config.bailian.api_key = "test_key"
        mock_config.bailian.llm_model = "qwen-max"
        mock_config.bailian.video_model = "wan2.6-i2v-flash"
        mock_config.bailian.audio_model = "sambert-zhichu-v1"
        mock_config.bailian.default_voice = "zhixiaobai"
        mock_config.bailian.max_concurrent = 5
        mock_config.bailian.timeout = 600
        mock_config.douyin.output_specs = Mock()
        mock_config.douyin.subtitle_styles = {}
        mock_config.douyin.shot_rules = {}
        mock_config.douyin.script_structure = {}
        mock_config.output.base_dir = "./outputs"
        mock_config.output.videos_dir = "./outputs/videos"
        mock_config.output.clips_dir = "./outputs/clips"
        mock_config.output.metadata_dir = "./outputs/metadata"
        mock_config.output.keep_intermediate = False
        mock_config.output.format = "mp4"
        mock_config.cache.enabled = True
        mock_config.cache.clips_dir = "./cache/clips"
        mock_config.cache.audio_dir = "./cache/audio"
        mock_config.cache.analysis_dir = "./cache/analysis"
        mock_config.cache.scripts_dir = "./cache/scripts"
        mock_config.cache.storyboards_dir = "./cache/storyboards"

        mock_settings.return_value = mock_config

        from src.core.orchestration import WorkflowState

        orchestrator = WorkflowOrchestrator()

        # Test initial state
        assert orchestrator.current_state == WorkflowState.INIT

        # Test state change
        orchestrator.monitor.set_state(WorkflowState.ANALYZING)
        assert orchestrator.current_state == WorkflowState.ANALYZING

        orchestrator.monitor.set_state(WorkflowState.COMPLETED)
        assert orchestrator.current_state == WorkflowState.COMPLETED

    @patch("src.core.orchestrator.get_settings")
    def test_save_and_load_script(self, mock_settings, tmp_path):
        """Test script saving and loading."""
        # Setup mock config
        mock_config = Mock()
        mock_config.bailian.api_key = "test_key"
        mock_config.bailian.llm_model = "qwen-max"
        mock_config.bailian.video_model = "wan2.6-i2v-flash"
        mock_config.bailian.audio_model = "sambert-zhichu-v1"
        mock_config.bailian.default_voice = "zhixiaobai"
        mock_config.bailian.max_concurrent = 5
        mock_config.bailian.timeout = 600
        mock_config.douyin.output_specs = Mock()
        mock_config.douyin.subtitle_styles = {}
        mock_config.douyin.shot_rules = {}
        mock_config.douyin.script_structure = {}
        mock_config.output.base_dir = str(tmp_path)
        mock_config.output.videos_dir = str(tmp_path / "videos")
        mock_config.output.clips_dir = str(tmp_path / "clips")
        mock_config.output.metadata_dir = str(tmp_path / "metadata")
        mock_config.output.keep_intermediate = False
        mock_config.output.format = "mp4"
        mock_config.cache.enabled = True
        mock_config.cache.clips_dir = "./cache/clips"
        mock_config.cache.audio_dir = "./cache/audio"
        mock_config.cache.analysis_dir = "./cache/analysis"
        mock_config.cache.scripts_dir = "./cache/scripts"
        mock_config.cache.storyboards_dir = "./cache/storyboards"

        mock_settings.return_value = mock_config

        from src.models import Section, SectionType, DouyinScript, DouyinMetadata

        # Create test script
        sections = [
            Section(
                section_id="s1",
                type=SectionType.HOOK,
                content="测试内容",
                duration=3.0,
                visual_cue="测试画面",
                subtitle_style="normal",
            )
        ]

        script = DouyinScript(
            title="测试标题",
            total_duration=3.0,
            word_count=10,
            sections=sections,
            full_text="测试内容",
            douyin_metadata=DouyinMetadata(
                suggested_title="建议标题",
                description="描述",
                hashtags=["#标签1"],
                cover_text="封面文字",
            ),
        )

        orchestrator = WorkflowOrchestrator()
        output_path = tmp_path / "test_script.json"

        # Test saving
        orchestrator._save_script(script, output_path)
        assert output_path.exists()

        # Test loading
        import json
        with open(output_path, encoding="utf-8") as f:
            data = json.load(f)

        assert data["title"] == "测试标题"
        assert data["word_count"] == 10
        assert "douyin_metadata" in data

    @patch("src.core.orchestrator.get_settings")
    def test_metadata_generation(self, mock_settings):
        """Test metadata generation."""
        # Setup mock config
        mock_config = Mock()
        mock_config.bailian.api_key = "test_key"
        mock_config.bailian.llm_model = "qwen-max"
        mock_config.bailian.video_model = "wan2.6-i2v-flash"
        mock_config.bailian.audio_model = "sambert-zhichu-v1"
        mock_config.bailian.default_voice = "zhixiaobai"
        mock_config.bailian.max_concurrent = 5
        mock_config.bailian.timeout = 600
        mock_config.douyin.output_specs = Mock()
        mock_config.douyin.subtitle_styles = {}
        mock_config.douyin.shot_rules = {}
        mock_config.douyin.script_structure = {}
        mock_config.output.base_dir = "./outputs"
        mock_config.output.videos_dir = "./outputs/videos"
        mock_config.output.clips_dir = "./outputs/clips"
        mock_config.output.metadata_dir = "./outputs/metadata"
        mock_config.output.keep_intermediate = False
        mock_config.output.format = "mp4"
        mock_config.cache.enabled = True
        mock_config.cache.clips_dir = "./cache/clips"
        mock_config.cache.audio_dir = "./cache/audio"
        mock_config.cache.analysis_dir = "./cache/analysis"
        mock_config.cache.scripts_dir = "./cache/scripts"
        mock_config.cache.storyboards_dir = "./cache/storyboards"

        mock_settings.return_value = mock_config

        from src.models import Shot, ShotType, Transition, TransitionType, Storyboard

        # Create test storyboard
        shot = Shot(
            shot_id="shot_001",
            sequence=1,
            visual_prompt="测试画面",
            audio_text="测试音频",
            duration=3.0,
            shot_type=ShotType.CLOSE_UP,
            camera="eye_level",
            transition=Transition(type=TransitionType.CUT, duration=0.2),
            style_tags=["抖音风"],
        )

        storyboard = Storyboard(
            storyboard_id="test_sb",
            script_id="test_script",
            total_shots=1,
            aspect_ratio="9:16",
            shots=[shot],
            total_duration=3.0,
        )

        orchestrator = WorkflowOrchestrator()
        metadata = orchestrator._generate_metadata(storyboard)

        assert "request_id" in metadata
        assert metadata["total_shots"] == 1
        assert metadata["aspect_ratio"] == "9:16"
        assert "created_at" in metadata
