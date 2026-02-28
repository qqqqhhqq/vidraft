"""Test suite for video client module."""

import pytest
from unittest.mock import AsyncMock, Mock, patch

from src.generators.video_client import VideoGeneratorClient, VideoGenerationResult


class TestVideoGenerationResult:
    """Test video generation result."""

    def test_init(self):
        """Test initialization."""
        result = VideoGenerationResult(
            task_id="test_123",
            status="succeeded",
            video_url="https://example.com/video.mp4",
        )
        assert result.task_id == "test_123"
        assert result.status == "succeeded"
        assert result.video_url == "https://example.com/video.mp4"
        assert result.is_successful() is True

    def test_is_successful_true(self):
        """Test successful result."""
        result = VideoGenerationResult(
            task_id="test_123",
            status="succeeded",
            video_url="https://example.com/video.mp4",
        )
        assert result.is_successful() is True

    def test_is_successful_false_no_url(self):
        """Test failed result (no URL)."""
        result = VideoGenerationResult(
            task_id="test_123",
            status="succeeded",
            video_url=None,
        )
        assert result.is_successful() is False

    def test_is_successful_false_failed_status(self):
        """Test failed result (failed status)."""
        result = VideoGenerationResult(
            task_id="test_123",
            status="failed",
            video_url=None,
            error="Generation failed",
        )
        assert result.is_successful() is False


class TestVideoGeneratorClient:
    """Test video generator client."""

    def test_init(self):
        """Test initialization."""
        with patch("src.generators.video_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.api_provider = "volcengine"
            mock_config.volcengine.api_key = "test_key"
            mock_config.volcengine.max_concurrent = 5
            mock_config.volcengine.timeout = 600
            mock_config.volcengine.video_model = "doubao-seedance-1-5-pro-251215"
            mock_config.volcengine.watermark = False
            mock_config.bailian.api_key = "test_key"
            mock_config.bailian.max_concurrent = 5
            mock_config.bailian.timeout = 600
            mock_config.bailian.video_model = "wan2.6-i2v-flash"
            mock_config.cache.clips_dir = "./cache/clips"

            mock_settings.return_value = mock_config

            client = VideoGeneratorClient(api_key="custom_key", cache_enabled=False)

            assert client.api_key == "custom_key"
            assert client.max_concurrent == 5
            assert client.model == "doubao-seedance-1-5-pro-251215"

    def test_cache_key_generation(self):
        """Test cache key generation."""
        with patch("src.generators.video_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.api_provider = "volcengine"
            mock_config.volcengine.api_key = "test_key"
            mock_config.volcengine.max_concurrent = 5
            mock_config.volcengine.timeout = 600
            mock_config.volcengine.video_model = "doubao-seedance-1-5-pro-251215"
            mock_config.volcengine.watermark = False
            mock_config.bailian.api_key = "test_key"
            mock_config.bailian.max_concurrent = 5
            mock_config.bailian.timeout = 600
            mock_config.bailian.video_model = "wan2.6-i2v-flash"
            mock_config.cache.clips_dir = "./cache/clips"

            mock_settings.return_value = mock_config

            client = VideoGeneratorClient(api_key="test_key", cache_enabled=False)

            key1 = client._get_cache_key("prompt1", 3.0, "720P")
            key2 = client._get_cache_key("prompt1", 3.0, "720P")
            key3 = client._get_cache_key("prompt1", 5.0, "720P")
            key4 = client._get_cache_key("prompt1", 3.0, "720P", "http://img.url")

            assert key1 == key2
            assert key1 != key3
            assert key1 != key4  # Different image URL

    def test_build_request_data(self):
        """Test request data building."""
        with patch("src.generators.video_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.api_provider = "volcengine"
            mock_config.volcengine.api_key = "test_key"
            mock_config.volcengine.max_concurrent = 5
            mock_config.volcengine.timeout = 600
            mock_config.volcengine.video_model = "doubao-seedance-1-5-pro-251215"
            mock_config.volcengine.watermark = False
            mock_config.bailian.api_key = "test_key"
            mock_config.bailian.max_concurrent = 5
            mock_config.bailian.timeout = 600
            mock_config.bailian.video_model = "wan2.6-i2v-flash"
            mock_config.cache.clips_dir = "./cache/clips"

            mock_settings.return_value = mock_config

            client = VideoGeneratorClient(api_key="test_key", cache_enabled=False)

            # Test Volcengine provider
            assert client.model == "doubao-seedance-1-5-pro-251215"
            assert client.api_provider == "volcengine"
            assert client.watermark is False

    def test_bailian_provider(self):
        """Test Bailian provider initialization."""
        with patch("src.generators.video_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.api_provider = "bailian"
            mock_config.bailian.api_key = "test_key"
            mock_config.bailian.max_concurrent = 3
            mock_config.bailian.timeout = 300
            mock_config.bailian.video_model = "wan2.6-i2v-flash"
            mock_config.bailian.video_base_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/video-generation"
            mock_config.volcengine.api_key = "volc_key"
            mock_config.volcengine.max_concurrent = 5
            mock_config.volcengine.timeout = 600
            mock_config.volcengine.video_model = "doubao-seedance-1-5-pro-251215"
            mock_config.cache.clips_dir = "./cache/clips"

            mock_settings.return_value = mock_config

            client = VideoGeneratorClient(cache_enabled=False)

            assert client.api_provider == "bailian"
            assert client.model == "wan2.6-i2v-flash"
            assert client.max_concurrent == 3
