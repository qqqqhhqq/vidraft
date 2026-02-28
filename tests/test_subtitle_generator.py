"""Test suite for subtitle generator module."""

import pytest
from unittest.mock import Mock, patch

from src.processors.subtitle_generator import SubtitleGenerator


class TestSubtitleGenerator:
    """Test subtitle generator."""

    @patch("src.processors.subtitle_generator.get_settings")
    def test_init(self, mock_settings):
        """Test initialization."""
        mock_config = Mock()
        mock_settings.return_value = mock_config

        generator = SubtitleGenerator()
        assert generator is not None
        assert hasattr(generator, "settings")

    def test_format_srt_time(self):
        """Test SRT time formatting."""
        generator = SubtitleGenerator()

        assert generator._format_srt_time(0.0) == "00:00:00,000"
        assert generator._format_srt_time(1.5) == "00:00:01,500"
        assert generator._format_srt_time(61.123) == "00:01:01,123"
        assert generator._format_srt_time(3661.999) == "01:01:01,999"

    def test_format_ass_time(self):
        """Test ASS time formatting."""
        generator = SubtitleGenerator()

        assert generator._format_ass_time(0.0) == "0:00:00.00"
        assert generator._format_ass_time(1.5) == "0:00:01.50"
        assert generator._format_ass_time(61.12) == "0:01:01.12"
        assert generator._format_ass_time(3661.99) == "1:01:01.99"

    def test_parse_color(self):
        """Test color parsing."""
        generator = SubtitleGenerator()

        # Test named colors
        assert generator._parse_color("white") == "&H00FFFFFF"
        assert generator._parse_color("black") == "&H00000000"

        # Test hex colors
        result = generator._parse_color("#FF0000")  # Red
        assert result.startswith("&H00")

    def test_color_to_bgra(self):
        """Test color to BGRA conversion."""
        generator = SubtitleGenerator()

        assert generator._color_to_bgra("white") == "FFFFFF"
        assert generator._color_to_bgra("black") == "000000"
        assert generator._color_to_bgra("#FF0000") == "0000FF"  # RGB to BGR

    def test_generate_srt_content(self):
        """Test SRT content generation."""
        generator = SubtitleGenerator()

        shots = [
            {
                "duration": 3.0,
                "subtitle": {"text": "第一句字幕", "style": "normal"},
            },
            {
                "duration": 2.0,
                "subtitle": {"text": "第二句字幕", "style": "normal"},
            },
        ]

        content = generator._generate_srt_content(shots)

        assert "1" in content
        assert "2" in content
        assert "第一句字幕" in content
        assert "第二句字幕" in content
        assert "00:00:00,000" in content
        assert "00:00:03,000" in content

    def test_generate_srt_file(self, tmp_path):
        """Test SRT file generation."""
        generator = SubtitleGenerator()

        shots = [
            {
                "duration": 3.0,
                "subtitle": {"text": "测试字幕", "style": "normal"},
            },
        ]

        output_file = tmp_path / "test.srt"
        result_path = generator.generate_srt(shots, str(output_file))

        assert Path(result_path).exists()

        with open(result_path, encoding="utf-8") as f:
            content = f.read()
            assert "测试字幕" in content

    def test_generate_ass_content(self):
        """Test ASS content generation."""
        generator = SubtitleGenerator()

        shots = [
            {
                "duration": 3.0,
                "subtitle": {"text": "测试字幕", "style": "large_bold"},
            },
        ]

        content = generator._generate_ass_content(shots, "douyin_default")

        assert "[Script Info]" in content
        assert "[V4+ Styles]" in content
        assert "[Events]" in content
        assert "测试字幕" in content
        assert "DouyinLarge_bold" in content

    def test_generate_ass_file(self, tmp_path):
        """Test ASS file generation."""
        generator = SubtitleGenerator()

        shots = [
            {
                "duration": 3.0,
                "subtitle": {"text": "测试字幕", "style": "normal"},
            },
        ]

        output_file = tmp_path / "test.ass"
        result_path = generator.generate_ass(shots, str(output_file))

        assert Path(result_path).exists()

        with open(result_path, encoding="utf-8") as f:
            content = f.read()
            assert "[Script Info]" in content

    def test_shots_without_subtitle(self, tmp_path):
        """Test handling shots without subtitles."""
        generator = SubtitleGenerator()

        shots = [
            {
                "duration": 3.0,
                # No subtitle
            },
        ]

        output_file = tmp_path / "test.srt"
        result_path = generator.generate_srt(shots, str(output_file))

        # 应该创建文件，但内容可能为空或只有序号
        assert Path(result_path).exists()

    def test_empty_text_subtitle(self, tmp_path):
        """Test handling empty text subtitles."""
        generator = SubtitleGenerator()

        shots = [
            {
                "duration": 3.0,
                "subtitle": {"text": "", "style": "normal"},
            },
        ]

        output_file = tmp_path / "test.srt"
        result_path = generator.generate_srt(shots, str(output_file))

        assert Path(result_path).exists()

    def test_get_subtitle_ffmpeg_config(self):
        """Test FFmpeg subtitle config generation."""
        generator = SubtitleGenerator()

        config = generator._get_subtitle_ffmpeg_config("large_bold")

        assert isinstance(config, str)
        assert "FontName=" in config
        assert "FontSize=" in config
