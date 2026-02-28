"""Test suite for image client module."""

import pytest
from unittest.mock import AsyncMock, Mock, patch

from src.generators.image_client import ImageGeneratorClient


class TestImageGeneratorClient:
    """Test image generator client."""

    def test_init_volcengine(self):
        """Test Volcengine provider initialization."""
        with patch("src.generators.image_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.api_provider = "volcengine"
            mock_config.volcengine.api_key = "test_key"
            mock_config.volcengine.image_model = "doubao-seedream-4-5-251128"
            mock_config.volcengine.base_url = "https://operator.las.cn-beijing.volces.com/api/v1"
            mock_config.volcengine.watermark = False
            mock_config.bailian.api_key = "bailian_key"
            mock_config.bailian.image_model = "wan2.6-t2i"
            mock_config.bailian.image_base_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
            mock_config.cache.images_dir = "./cache/images"

            mock_settings.return_value = mock_config

            client = ImageGeneratorClient(api_key="custom_key", cache_enabled=False)

            assert client.api_key == "custom_key"
            assert client.model == "doubao-seedream-4-5-251128"
            assert client.api_provider == "volcengine"
            assert client.watermark is False

    def test_init_bailian(self):
        """Test Bailian provider initialization."""
        with patch("src.generators.image_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.api_provider = "bailian"
            mock_config.bailian.api_key = "test_key"
            mock_config.bailian.image_model = "wan2.6-t2i"
            mock_config.bailian.image_base_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
            mock_config.volcengine.api_key = "volc_key"
            mock_config.volcengine.image_model = "doubao-seedream-4-5-251128"
            mock_config.volcengine.base_url = "https://operator.las.cn-beijing.volces.com/api/v1"
            mock_config.volcengine.watermark = False
            mock_config.cache.images_dir = "./cache/images"

            mock_settings.return_value = mock_config

            client = ImageGeneratorClient(cache_enabled=False)

            assert client.api_key == "test_key"
            assert client.model == "wan2.6-t2i"
            assert client.api_provider == "bailian"
            assert client.watermark is False

    def test_cache_key_generation(self):
        """Test cache key generation."""
        with patch("src.generators.image_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.api_provider = "volcengine"
            mock_config.volcengine.api_key = "test_key"
            mock_config.volcengine.image_model = "doubao-seedream-4-5-251128"
            mock_config.volcengine.base_url = "https://operator.las.cn-beijing.volces.com/api/v1"
            mock_config.volcengine.watermark = False
            mock_config.bailian.api_key = "bailian_key"
            mock_config.bailian.image_model = "wan2.6-t2i"
            mock_config.cache.images_dir = "./cache/images"

            mock_settings.return_value = mock_config

            client = ImageGeneratorClient(api_key="test_key", cache_enabled=False)

            key1 = client._get_cache_key("prompt1", "768*1360")
            key2 = client._get_cache_key("prompt1", "768*1360")
            key3 = client._get_cache_key("prompt1", "1280*1280")

            assert key1 == key2
            assert key1 != key3  # Different size
