"""Test suite for cover generator module."""

import pytest
from unittest.mock import Mock, patch

from src.utils.cover_generator import CoverGenerator, CoverText


class TestCoverGenerator:
    """Test cover generator."""

    @patch("src.utils.cover_generator.get_settings")
    def test_init(self, mock_settings):
        """Test initialization."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = CoverGenerator()

        assert generator is not None
        assert generator.cache_enabled is True

    @patch("src.utils.cover_generator.get_settings")
    def test_get_default_cover(self, mock_settings):
        """Test default cover generation."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = CoverGenerator()
        cover = generator._get_default_cover("认知失调", "为什么你死活不肯认错？")

        assert isinstance(cover, CoverText)
        assert cover.main_title == "认知失调"
        assert "为什么你死活不肯认错" in cover.subtitle
        assert cover.cta_text == "关注我了解更多"

    @patch("src.utils.cover_generator.get_settings")
    def test_parse_cover_text(self, mock_settings):
        """Test cover text parsing."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = CoverGenerator()

        json_text = '''{
  "main_title": "死不认错",
  "subtitle": "原来是大脑在保护你",
  "accent_text": "大脑",
  "cta_text": "关注我了解更多心理知识"
}'''

        cover = generator._parse_cover_text(json_text)

        assert cover.main_title == "死不认错"
        assert cover.subtitle == "原来是大脑在保护你"
        assert cover.accent_text == "大脑"
        assert "关注我" in cover.cta_text

    @patch("src.utils.cover_generator.get_settings")
    def test_format_for_design(self, mock_settings):
        """Test design formatting."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = CoverGenerator()
        cover = CoverText(
            main_title="测试标题",
            subtitle="测试副标题",
            accent_text="强调",
            cta_text="关注我",
        )

        design = generator.format_for_design(cover)

        assert "main_title" in design
        assert "subtitle" in design
        assert design["main_title"]["text"] == "测试标题"
        assert design["main_title"]["font_size"] == 120
        assert design["subtitle"]["font_size"] == 60
        assert design["main_title"]["position"]["x"] == 540
        assert design["main_title"]["position"]["y"] == 600

    @patch("src.utils.cover_generator.get_settings")
    def test_cover_text_dataclass(self, mock_settings):
        """Test CoverText dataclass."""
        cover = CoverText(
            main_title="标题",
            subtitle="副标题",
            accent_text="强调",
            cta_text="CTA",
        )

        assert cover.main_title == "标题"
        assert cover.subtitle == "副标题"
        assert cover.accent_text == "强调"
        assert cover.cta_text == "CTA"

    @patch("src.utils.cover_generator.get_settings")
    def test_generate_style_variations(self, mock_settings):
        """Test style variations."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = CoverGenerator()
        cover = CoverText(
            main_title="测试",
            subtitle="副标题",
            accent_text="",
            cta_text="",
        )

        variations = generator.generate_style_variations(cover, count=3)

        assert len(variations) == 3
        assert variations[0]["name"] == "爆款风"
        assert variations[1]["name"] == "学术风"
        assert variations[2]["name"] == "活力风"
        assert all("background" in v for v in variations)
        assert all("main_title" in v for v in variations)

    @patch("src.utils.cover_generator.get_settings")
    def test_cache_key_generation(self, mock_settings):
        """Test cache key generation."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = CoverGenerator()

        key1 = generator._get_cache_key("概念", "标题", "钩子", "风格")
        key2 = generator._get_cache_key("概念", "标题", "钩子", "风格")
        key3 = generator._get_cache_key("不同", "标题", "钩子", "风格")

        assert key1 == key2
        assert key1 != key3
        assert len(key1) == 32
