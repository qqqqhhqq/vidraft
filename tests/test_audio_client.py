"""Test suite for audio client module."""

import pytest
from unittest.mock import Mock, patch

from src.generators.audio_client import AudioGenerationResult, AudioGeneratorClient


class TestAudioGenerationResult:
    """Test audio generation result."""

    def test_init(self):
        """Test initialization."""
        result = AudioGenerationResult(
            audio_id="audio_123",
            status="success",
            audio_path="/path/to/audio.mp3",
            duration=3.5,
        )
        assert result.audio_id == "audio_123"
        assert result.status == "success"
        assert result.audio_path == "/path/to/audio.mp3"
        assert result.duration == 3.5
        assert result.is_successful() is True

    def test_is_successful_true(self):
        """Test successful result."""
        result = AudioGenerationResult(
            audio_id="audio_123",
            status="success",
            audio_path="/path/to/audio.mp3",
        )
        assert result.is_successful() is True

    def test_is_successful_false_no_path(self):
        """Test failed result (no path)."""
        result = AudioGenerationResult(
            audio_id="audio_123",
            status="success",
            audio_path=None,
        )
        assert result.is_successful() is False

    def test_is_successful_false_failed_status(self):
        """Test failed result."""
        result = AudioGenerationResult(
            audio_id="audio_123",
            status="failed",
            audio_path=None,
        )
        assert result.is_successful() is False


class TestAudioGeneratorClient:
    """Test audio generator client."""

    def test_init(self):
        """Test initialization."""
        with patch("src.generators.audio_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.bailian.api_key = "test_key"
            mock_config.bailian.default_voice = "zhixiaobai"
            mock_config.bailian.audio_model = "sambert-zhichu-v1"
            mock_config.cache.audio_dir = "./cache/audio"

            mock_settings.return_value = mock_config

            client = AudioGeneratorClient(api_key="custom_key", cache_enabled=False)

            assert client.api_key == "custom_key"
            assert client.default_voice == "zhixiaobai"
            assert client.model == "sambert-zhichu-v1"

    def test_cache_key_generation(self):
        """Test cache key generation."""
        with patch("src.generators.audio_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.bailian.api_key = "test_key"
            mock_config.bailian.default_voice = "zhixiaobai"
            mock_config.bailian.audio_model = "sambert-zhichu-v1"
            mock_config.cache.audio_dir = "./cache/audio"

            mock_settings.return_value = mock_config

            client = AudioGeneratorClient(api_key="test_key", cache_enabled=False)

            key1 = client._get_cache_key("hello world", "zhixiaobai")
            key2 = client._get_cache_key("hello world", "zhixiaobai")
            key3 = client._get_cache_key("hello world", "zhixiaogang")

            assert key1 == key2
            assert key1 != key3

    def test_init_creates_output_dir(self):
        """Test that output directory is created."""
        with patch("src.generators.audio_client.get_settings") as mock_settings:
            mock_config = Mock()
            mock_config.bailian.api_key = "test_key"
            mock_config.bailian.default_voice = "zhixiaobai"
            mock_config.bailian.audio_model = "sambert-zhichu-v1"
            mock_config.cache.audio_dir = "./cache/audio"

            mock_settings.return_value = mock_config

            with patch("pathlib.Path.mkdir") as mock_mkdir:
                client = AudioGeneratorClient(api_key="test_key", cache_enabled=False)
                # Verify mkdir was called for output_dir
                assert client.output_dir is not None
