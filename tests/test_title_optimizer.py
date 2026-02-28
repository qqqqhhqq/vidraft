"""Test suite for title optimizer module."""

import pytest
from unittest.mock import Mock, patch

from src.utils.title_optimizer import TitleOptimizer, TitleSuggestion


class TestTitleOptimizer:
    """Test title optimizer."""

    @patch("src.utils.title_optimizer.get_settings")
    def test_init(self, mock_settings):
        """Test initialization."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()

        assert optimizer is not None
        assert optimizer.cache_enabled is True

    @patch("src.utils.title_optimizer.get_settings")
    def test_get_default_suggestions(self, mock_settings):
        """Test default suggestions."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()
        suggestions = optimizer._get_default_suggestions("认知失调理论解析", 5)

        assert len(suggestions) >= 1
        assert all(isinstance(s, TitleSuggestion) for s in suggestions)
        assert suggestions[0].title == "认知失调理论解析"

    @patch("src.utils.title_optimizer.get_settings")
    def test_analyze_title_good(self, mock_settings):
        """Test title analysis - good title."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()
        result = optimizer.analyze_title("为什么你总是学不会？3个方法帮你提升效率！")

        assert "score" in result
        assert result["score"] >= 70  # Should score high
        assert "feedback" in result
        assert len(result["feedback"]) > 0

    @patch("src.utils.title_optimizer.get_settings")
    def test_analyze_title_short(self, mock_settings):
        """Test title analysis - short title."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()
        result = optimizer.analyze_title("认知失调")

        assert "score" in result
        assert result["score"] < 70  # Should score lower
        assert any("较短" in f for f in result["feedback"])

    @patch("src.utils.title_optimizer.get_settings")
    def test_analyze_title_long(self, mock_settings):
        """Test title analysis - long title."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()
        result = optimizer.analyze_title("这是一个非常非常非常非常非常非常非常非常非常长的标题")

        assert "score" in result
        assert any("较长" in f for f in result["feedback"])

    @patch("src.utils.title_optimizer.get_settings")
    def test_analyze_title_question(self, mock_settings):
        """Test title analysis - question."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()
        result = optimizer.analyze_title("为什么你死活不肯认错？")

        assert "score" in result
        assert any("疑问句" in f for f in result["feedback"])

    @patch("src.utils.title_optimizer.get_settings")
    def test_analyze_title_exclamation(self, mock_settings):
        """Test title analysis - exclamation."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()
        result = optimizer.analyze_title("这个习惯正在毁掉你的大脑！")

        assert "score" in result
        assert any("感叹句" in f or "冲击力" in f for f in result["feedback"])

    @patch("src.utils.title_optimizer.get_settings")
    def test_analyze_title_numbers(self, mock_settings):
        """Test title analysis - numbers."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()
        result = optimizer.analyze_title("3个方法让你效率翻倍")

        assert "score" in result
        assert any("数字" in f for f in result["feedback"])

    @patch("src.utils.title_optimizer.get_settings")
    def test_get_improvement_suggestions(self, mock_settings):
        """Test improvement suggestions."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()
        suggestions = optimizer._get_improvement_suggestions("认知失调理论")

        assert isinstance(suggestions, list)
        # Should suggest adding question mark or other improvements

    @patch("src.utils.title_optimizer.get_settings")
    def test_title_suggestion_dataclass(self, mock_settings):
        """Test TitleSuggestion dataclass."""
        suggestion = TitleSuggestion(
            title="优化标题",
            category="疑问型",
            score=85.0,
            reason="更有吸引力",
        )

        assert suggestion.title == "优化标题"
        assert suggestion.category == "疑问型"
        assert suggestion.score == 85.0
        assert suggestion.reason == "更有吸引力"

    @patch("src.utils.title_optimizer.get_settings")
    def test_cache_key_generation(self, mock_settings):
        """Test cache key generation."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        optimizer = TitleOptimizer()

        key1 = optimizer._get_cache_key("标题", "概念", "受众", 5)
        key2 = optimizer._get_cache_key("标题", "概念", "受众", 5)
        key3 = optimizer._get_cache_key("不同", "概念", "受众", 5)

        assert key1 == key2
        assert key1 != key3
        assert len(key1) == 32
