"""Test suite for hashtag generator module."""

import pytest
from unittest.mock import Mock, patch

from src.utils.hashtag_generator import HashtagGenerator


class TestHashtagGenerator:
    """Test hashtag generator."""

    @patch("src.utils.hashtag_generator.get_settings")
    def test_init(self, mock_settings):
        """Test initialization."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = HashtagGenerator()

        assert generator is not None
        assert generator.cache_enabled is True

    @patch("src.utils.hashtag_generator.get_settings")
    def test_generate_default_tags(self, mock_settings):
        """Test default tag generation."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = HashtagGenerator(cache_enabled=False)
        tags = generator._get_default_tags("教育", 5)

        assert len(tags) == 5
        assert all(tag.startswith("#") for tag in tags)
        assert "#知识科普" in tags

    @patch("src.utils.hashtag_generator.get_settings")
    def test_generate_psychology_tags(self, mock_settings):
        """Test psychology tag generation."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = HashtagGenerator(cache_enabled=False)
        tags = generator._get_default_tags("心理", 5)

        assert len(tags) == 5
        assert "#心理学" in tags
        assert "#心理健康" in tags

    @patch("src.utils.hashtag_generator.get_settings")
    def test_get_trending_tags(self, mock_settings):
        """Test trending tags."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = HashtagGenerator()
        tags = generator.get_trending_tags("教育", limit=10)

        assert len(tags) == 10
        assert all(isinstance(tag, str) for tag in tags)
        assert all(tag.startswith("#") for tag in tags)

    @patch("src.utils.hashtag_generator.get_settings")
    def test_parse_tags(self, mock_settings):
        """Test tag parsing."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = HashtagGenerator()

        text = """#心理学
#认知科学
#自我提升
#知识科普
#大学生"""

        tags = generator._parse_tags(text)

        assert len(tags) == 5
        assert "#心理学" in tags
        assert all(tag.startswith("#") for tag in tags)

    @patch("src.utils.hashtag_generator.get_settings")
    def test_cache_key_generation(self, mock_settings):
        """Test cache key generation."""
        mock_config = Mock()
        mock_config.cache.analysis_dir = "./cache/analysis"

        mock_settings.return_value = mock_config

        generator = HashtagGenerator()

        key1 = generator._get_cache_key("概念", "内容", "分类", 5)
        key2 = generator._get_cache_key("概念", "内容", "分类", 5)
        key3 = generator._get_cache_key("不同概念", "内容", "分类", 5)

        assert key1 == key2
        assert key1 != key3
        assert len(key1) == 32  # MD5 hash length
