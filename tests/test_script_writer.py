"""Test suite for script writer module."""

import pytest
from src.core.script_writer import ScriptWriter, ScriptGenerationError
from src.models import SectionType


class TestScriptWriter:
    """Test script writer."""

    def test_init(self):
        """Test initialization."""
        writer = ScriptWriter(api_key="test_key")
        assert writer.api_key == "test_key"
        assert writer.llm_model == "qwen-max"

    def test_cache_key_generation(self):
        """Test cache key generation."""
        writer = ScriptWriter(api_key="test_key")
        key1 = writer._get_cache_key("认知失调", 60, "douyin_viral")
        key2 = writer._get_cache_key("认知失调", 60, "douyin_viral")
        key3 = writer._get_cache_key("认知失调", 30, "douyin_viral")

        assert key1 == key2
        assert key1 != key3

    def test_parse_llm_response(self):
        """Test LLM response parsing."""
        writer = ScriptWriter(api_key="test_key")

        json_response = """{
            "title": "测试标题",
            "total_duration": 60,
            "word_count": 180,
            "sections": [
                {
                    "section_id": "s1",
                    "type": "hook",
                    "content": "开场内容",
                    "duration": 3.0,
                    "visual_cue": "画面描述",
                    "subtitle_style": "large_bold"
                }
            ],
            "full_text": "完整文案",
            "douyin_metadata": {
                "suggested_title": "建议标题",
                "description": "描述",
                "hashtags": ["#标签1"],
                "cover_text": "封面文字"
            }
        }"""

        result = writer._parse_llm_response(json_response)
        assert "title" in result
        assert result["title"] == "测试标题"
        assert len(result["sections"]) == 1

    def test_parse_sections(self):
        """Test section parsing."""
        writer = ScriptWriter(api_key="test_key")

        sections_data = [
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

        sections = writer._parse_sections(sections_data)
        assert len(sections) == 2
        assert sections[0].type == SectionType.HOOK
        assert sections[1].type == SectionType.CONCEPT
        assert sections[0].duration == 3.0

    def test_parse_script_from_dict(self):
        """Test script object creation."""
        writer = ScriptWriter(api_key="test_key")

        data = {
            "title": "测试标题",
            "total_duration": 60,
            "word_count": 180,
            "sections": [
                {
                    "section_id": "s1",
                    "type": "hook",
                    "content": "开场",
                    "duration": 3.0,
                    "visual_cue": "画面",
                    "subtitle_style": "large_bold",
                }
            ],
            "full_text": "完整文案",
            "douyin_metadata": {
                "suggested_title": "建议标题",
                "description": "描述",
                "hashtags": ["#标签"],
                "cover_text": "封面",
            },
        }

        script = writer._parse_script_from_dict(data)
        assert script.title == "测试标题"
        assert script.word_count == 180
        assert len(script.sections) == 1
        assert script.douyin_metadata is not None
        assert script.douyin_metadata.suggested_title == "建议标题"
