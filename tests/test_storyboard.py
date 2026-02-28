"""Test suite for storyboard designer module."""

import pytest
from unittest.mock import Mock, patch

from src.core.storyboard import StoryboardDesigner, StoryboardError
from src.models import Section, SectionType, DouyinScript


class TestStoryboardDesigner:
    """Test storyboard designer."""

    def test_init(self):
        """Test initialization."""
        designer = StoryboardDesigner(api_key="test_key")
        assert designer.api_key == "test_key"
        assert designer.llm_model == "qwen-max"
        assert designer.shot_rules["min_duration"] == 2.0
        assert designer.shot_rules["max_duration"] == 5.0

    def test_cache_key_generation(self):
        """Test cache key generation."""
        designer = StoryboardDesigner(api_key="test_key")
        key1 = designer._get_cache_key("script_123", "9:16")
        key2 = designer._get_cache_key("script_123", "9:16")
        key3 = designer._get_cache_key("script_123", "16:9")

        assert key1 == key2
        assert key1 != key3

    def test_calculate_expected_shot_count(self):
        """Test shot count calculation."""
        designer = StoryboardDesigner(api_key="test_key")

        # 60秒视频
        min_shots, max_shots = designer._calculate_expected_shot_count(60)
        assert min_shots == 12  # 60 / 5
        assert max_shots == 30  # 60 / 2

        # 30秒视频
        min_shots, max_shots = designer._calculate_expected_shot_count(30)
        assert min_shots == 6  # 30 / 5
        assert max_shots == 15  # 30 / 2

    def test_parse_llm_response(self):
        """Test LLM response parsing."""
        designer = StoryboardDesigner(api_key="test_key")

        json_response = """```json
        {
            "storyboard_id": "storyboard_test",
            "script_id": "script_123",
            "total_shots": 3,
            "aspect_ratio": "9:16",
            "shots": [
                {
                    "shot_id": "shot_001",
                    "sequence": 1,
                    "visual_prompt": "测试画面",
                    "audio_text": "测试音频",
                    "duration": 3.0,
                    "shot_type": "close_up",
                    "camera": "eye_level",
                    "transition": {"type": "cut", "duration": 0.2},
                    "style_tags": ["抖音风"],
                    "subtitle": {"text": "测试字幕", "style": "large_bold"}
                }
            ],
            "total_duration": 9.0,
            "metadata": {"shot_pacing": "fast"}
        }
        ```"""

        result = designer._parse_llm_response(json_response)
        assert "shots" in result
        assert result["total_shots"] == 3
        assert len(result["shots"]) == 1

    def test_parse_shots(self):
        """Test shot parsing."""
        designer = StoryboardDesigner(api_key="test_key")

        shots_data = [
            {
                "shot_id": "shot_001",
                "sequence": 1,
                "visual_prompt": "画面1",
                "audio_text": "音频1",
                "duration": 3.0,
                "shot_type": "close_up",
                "camera": "eye_level",
                "transition": {"type": "cut", "duration": 0.2},
                "style_tags": ["标签1"],
                "subtitle": {"text": "字幕1", "style": "large_bold"},
            },
            {
                "shot_id": "shot_002",
                "sequence": 2,
                "visual_prompt": "画面2",
                "audio_text": "音频2",
                "duration": 2.5,
                "shot_type": "graphic",
                "camera": "high_angle",
                "transition": {"type": "fade", "duration": 0.3},
                "style_tags": ["标签2"],
            },
        ]

        shots = designer._parse_shots(shots_data)
        assert len(shots) == 2
        assert shots[0].shot_id == "shot_001"
        assert shots[0].duration == 3.0
        assert shots[1].shot_type.value == "graphic"

    def test_validate_storyboard_valid(self):
        """Test storyboard validation with valid data."""
        designer = StoryboardDesigner(api_key="test_key")

        storyboard = {
            "storyboard_id": "test",
            "script_id": "script_123",
            "total_shots": 5,
            "shots": [
                {
                    "shot_id": f"shot_00{i}",
                    "sequence": i,
                    "visual_prompt": "test",
                    "audio_text": "test",
                    "duration": 3.0,
                    "shot_type": "close_up",
                    "camera": "eye_level",
                    "transition": {"type": "cut", "duration": 0.2},
                    "style_tags": [],
                }
                for i in range(1, 6)
            ],
            "total_duration": 15.0,
        }

        assert designer._validate_storyboard(storyboard) is True

    def test_validate_storyboard_missing_field(self):
        """Test storyboard validation with missing field."""
        designer = StoryboardDesigner(api_key="test_key")

        storyboard = {
            "storyboard_id": "test",
            # Missing script_id
            "total_shots": 5,
            "shots": [],
            "total_duration": 15.0,
        }

        assert designer._validate_storyboard(storyboard) is False

    def test_validate_storyboard_no_shots(self):
        """Test storyboard validation with no shots."""
        designer = StoryboardDesigner(api_key="test_key")

        storyboard = {
            "storyboard_id": "test",
            "script_id": "script_123",
            "total_shots": 0,
            "shots": [],
            "total_duration": 0,
        }

        assert designer._validate_storyboard(storyboard) is False

    def test_generate_visual_prompt(self):
        """Test visual prompt generation."""
        designer = StoryboardDesigner(api_key="test_key")

        # Test different section types
        section_hook = {"type": "hook", "content": "测试"}
        prompt = designer._generate_visual_prompt(section_hook, 0, 1)
        assert "抓眼球" in prompt
        assert "悬念感" in prompt

        section_concept = {"type": "concept", "content": "测试"}
        prompt = designer._generate_visual_prompt(section_concept, 0, 1)
        assert "图解动画" in prompt
        assert "可视化" in prompt

    def test_select_shot_type(self):
        """Test shot type selection."""
        designer = StoryboardDesigner(api_key="test_key")

        from src.models import ShotType

        assert designer._select_shot_type({"type": "hook"}) == ShotType.CLOSE_UP
        assert designer._select_shot_type({"type": "concept"}) == ShotType.GRAPHIC
        assert designer._select_shot_type({"type": "example"}) == ShotType.SCENE
        assert designer._select_shot_type({"type": "summary"}) == ShotType.CLOSE_UP

    def test_design_from_sections(self):
        """Test designing storyboard from sections."""
        designer = StoryboardDesigner(api_key="test_key")

        sections = [
            {
                "section_id": "s1",
                "type": "hook",
                "content": "开场内容",
                "duration": 3.0,
                "visual_cue": "画面",
                "subtitle_style": "large_bold",
            },
            {
                "section_id": "s2",
                "type": "concept",
                "content": "概念内容",
                "duration": 15.0,
                "visual_cue": "画面",
                "subtitle_style": "highlight",
            },
        ]

        storyboard = designer.design_from_sections(sections, "script_123")

        assert storyboard.total_shots >= 2
        assert storyboard.aspect_ratio == "9:16"
        assert len(storyboard.shots) > 0
        assert storyboard.total_duration > 0
        assert "shot_pacing" in storyboard.metadata
