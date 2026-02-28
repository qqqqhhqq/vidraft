"""Test suite for analyzer module."""

import pytest
from unittest.mock import Mock, patch

from src.core.analyzer import DemandAnalyzer, AnalysisError


class TestDemandAnalyzer:
    """Test demand analyzer."""

    def test_init(self):
        """Test initialization."""
        analyzer = DemandAnalyzer(api_key="test_key")
        assert analyzer.api_key == "test_key"
        assert analyzer.llm_model == "qwen-max"

    def test_cache_key_generation(self):
        """Test cache key generation."""
        analyzer = DemandAnalyzer(api_key="test_key")
        key1 = analyzer._get_cache_key("认知失调", "大学生", 60)
        key2 = analyzer._get_cache_key("认知失调", "大学生", 60)
        key3 = analyzer._get_cache_key("认知失调", "职场人", 60)

        assert key1 == key2
        assert key1 != key3

    @patch("src.core.analyzer.Generation.call")
    def test_parse_llm_response(self, mock_call):
        """Test LLM response parsing."""
        analyzer = DemandAnalyzer(api_key="test_key")

        # Test JSON response
        json_response = '''```json
        {
            "concepts": [{"name": "测试", "definition": "测试定义", "key_points": ["点1"], "difficulty_level": "入门"}],
            "narrative_structure": {"type": "douyin_viral"},
            "visual_style": {"type": "dynamic"},
            "duration_allocation": {"hook": 3},
            "douyin_optimization": {"hook_strategy": "question"}
        }
        ```'''

        result = analyzer._parse_llm_response(json_response)
        assert "concepts" in result
        assert result["concepts"][0]["name"] == "测试"

    def test_parse_llm_response_invalid_json(self):
        """Test parsing invalid JSON."""
        analyzer = DemandAnalyzer(api_key="test_key")

        with pytest.raises(AnalysisError):
            analyzer._parse_llm_response("not a json")

    def test_extract_concepts(self):
        """Test concept extraction."""
        analyzer = DemandAnalyzer(api_key="test_key")

        analysis = {
            "concepts": [
                {
                    "name": "认知失调",
                    "definition": "测试定义",
                    "key_points": ["点1", "点2"],
                    "difficulty_level": "中级",
                }
            ]
        }

        concepts = analyzer.extract_concepts(analysis)
        assert len(concepts) == 1
        assert concepts[0].name == "认知失调"
        assert len(concepts[0].key_points) == 2
