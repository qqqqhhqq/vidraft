"""Subtitle generator for Douyin-style videos."""

import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Optional

import ffmpeg
from ffmpeg._run import Error as FFmpegError

from src.config import get_settings

logger = logging.getLogger(__name__)


class SubtitleGenerator:
    """字幕生成器 - 抖音风格."""

    def __init__(self):
        """初始化字幕生成器."""
        self.settings = get_settings()
        self.douyin_styles = self.settings.douyin.output_specs

    def generate_srt(
        self,
        shots: list[dict[str, Any]],
        output_path: str,
    ) -> str:
        """生成SRT字幕文件.

        Args:
            shots: 镜头列表，每个包含 subtitle, duration, sequence
            output_path: 输出文件路径

        Returns:
            生成的SRT文件路径
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        srt_content = self._generate_srt_content(shots)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(srt_content)

        logger.info(f"SRT字幕已生成: {output_path}")
        return str(output_path)

    def _generate_srt_content(self, shots: list[dict]) -> str:
        """生成SRT格式内容.

        Args:
            shots: 镜头列表

        Returns:
            SRT格式字符串
        """
        lines = []
        current_time = 0.0

        for i, shot in enumerate(shots, start=1):
            subtitle = shot.get("subtitle")
            if not subtitle:
                continue

            text = subtitle.get("text", "")
            if not text:
                continue

            start_time = current_time
            end_time = current_time + shot["duration"]

            # SRT格式
            lines.append(str(i))
            lines.append(f"{self._format_srt_time(start_time)} --> {self._format_srt_time(end_time)}")
            lines.append(text)
            lines.append("")  # 空行

            current_time = end_time

        return "\n".join(lines)

    def _format_srt_time(self, seconds: float) -> str:
        """格式化时间为SRT格式.

        Args:
            seconds: 时间（秒）

        Returns:
            SRT格式时间字符串 (HH:MM:SS,mmm)
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def generate_ass(
        self,
        shots: list[dict[str, Any]],
        output_path: str,
        style_name: str = "douyin_default",
    ) -> str:
        """生成ASS字幕文件（支持样式和动画）.

        Args:
            shots: 镜头列表
            output_path: 输出文件路径
            style_name: 样式名称

        Returns:
            生成的ASS文件路径
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        ass_content = self._generate_ass_content(shots, style_name)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(ass_content)

        logger.info(f"ASS字幕已生成: {output_path}")
        return str(output_path)

    def _generate_ass_content(self, shots: list[dict], style_name: str) -> str:
        """生成ASS格式内容.

        Args:
            shots: 镜头列表
            style_name: 样式名称

        Returns:
            ASS格式字符串
        """
        lines = []

        # ASS头部
        lines.append("[Script Info]")
        lines.append("Title: Douyin Subtitles")
        lines.append("ScriptType: v4.00+")
        lines.append("WrapStyle: 0")
        lines.append("PlayResX: 1080")
        lines.append("PlayResY: 1920")
        lines.append("")

        # 样式定义
        lines.append("[V4+ Styles]")
        lines.append(
            f"Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"
        )

        # 默认样式（使用中文字体）
        lines.append(
            "Style: Default,Noto Sans CJK SC,60,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,2,1,2,10,10,30,1"
        )

        # 抖音样式（使用中文字体）
        styles = {
            "large_bold": {
                "font": "Noto Sans CJK SC",
                "size": 80,
                "color": "white",
                "outline": 3,
                "outline_color": "black",
            },
            "highlight": {
                "font": "Noto Sans CJK SC",
                "size": 90,
                "color": "#FFD700",
                "outline": 3,
                "outline_color": "black",
            },
            "normal": {
                "font": "Noto Sans CJK SC",
                "size": 70,
                "color": "white",
                "outline": 2,
                "outline_color": "black",
            },
        }

        for style_key, style_config in styles.items():
            name = f"Douyin{style_key.capitalize()}"
            font = style_config.get("font", "Arial")
            size = style_config.get("size", 60)
            color = self._parse_color(style_config.get("color", "white"))
            outline = style_config.get("outline", 2)
            outline_color = self._parse_color(style_config.get("outline_color", "black"))

            style_line = f"Style: {name},{font},{size},{color},{color},{outline_color},&H00000000,1,0,0,0,100,100,0,0,1,{outline},1,2,20,20,30,1"
            lines.append(style_line)

        lines.append("")

        # 事件
        lines.append("[Events]")
        lines.append("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")

        current_time = 0.0

        for shot in shots:
            subtitle = shot.get("subtitle")
            if not subtitle:
                current_time += shot["duration"]
                continue

            # 处理 SubtitleStyle 对象或字典
            if hasattr(subtitle, 'text'):
                # SubtitleStyle 对象
                text = subtitle.text
                style_type = subtitle.style or "normal"
            else:
                # 字典格式（向后兼容）
                text = subtitle.get("text", "")
                style_type = subtitle.get("style", "normal")

            if not text:
                current_time += shot["duration"]
                continue

            style_name_ass = f"Douyin{style_type.capitalize()}"

            start_time = self._format_ass_time(current_time)
            end_time = self._format_ass_time(current_time + shot["duration"])

            # ASS对话框行
            line = f"Dialogue: 0,{start_time},{end_time},{style_name_ass},,0,0,0,,{text}"
            lines.append(line)

            current_time += shot["duration"]

        return "\n".join(lines)

    def _format_ass_time(self, seconds: float) -> str:
        """格式化时间为ASS格式.

        Args:
            seconds: 时间（秒）

        Returns:
            ASS格式时间字符串 (H:MM:SS.CC)
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centis = int((seconds % 1) * 100)

        return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"

    def _parse_color(self, color: str) -> str:
        """解析颜色为ASS格式 (BGR).

        Args:
            color: 颜色名称或hex值

        Returns:
            ASS颜色格式 (&HAABBGGRR)
        """
        color_map = {
            "white": "&H00FFFFFF",
            "black": "&H00000000",
            "red": "&H000000FF",
            "green": "&H0000FF00",
            "blue": "&H00FF0000",
            "yellow": "&H0000FFFF",
        }

        if color in color_map:
            return color_map[color]

        # 处理hex颜色 (#RRGGBB)
        if color.startswith("#"):
            hex_color = color[1:]
            if len(hex_color) == 6:
                # 转换为BGR
                r = hex_color[0:2]
                g = hex_color[2:4]
                b = hex_color[4:6]
                return f"&H00{b}{g}{r}"

        return "&H00FFFFFF"  # 默认白色

    def generate_subtitle_image(
        self,
        text: str,
        output_path: str,
        style: str = "large_bold",
    ) -> str:
        """生成字幕图片（用于烧录到视频）.

        Args:
            text: 字幕文本
            output_path: 输出图片路径
            style: 字幕样式

        Returns:
            生成的图片路径
        """
        # 注意: 这个功能需要PIL库，暂时返回占位符
        # 实际实现可以使用 PIL + ImageFont + ImageDraw
        logger.warning("字幕图片生成功能待实现")
        return ""

    def burn_subtitles(
        self,
        video_path: str,
        subtitle_path: str,
        output_path: str,
        style: str = "large_bold",
    ) -> str:
        """将字幕烧录到视频（使用FFmpeg）.

        Args:
            video_path: 视频文件路径
            subtitle_path: 字幕文件路径（SRT或ASS）
            output_path: 输出视频路径
            style: 字幕样式

        Returns:
            输出视频路径
        """
        import shutil

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 如果输入输出路径相同，使用临时文件
        actual_output = str(output_path)
        needs_temp_file = (Path(video_path).resolve() == Path(output_path).resolve())

        if needs_temp_file:
            temp_dir = Path(tempfile.gettempdir())
            actual_output = str(temp_dir / f"subtitle_{output_path.name}")

        subtitle_config = self._get_subtitle_ffmpeg_config(style)

        try:
            # 使用FFmpeg的subtitles滤镜烧录字幕
            input_video = ffmpeg.input(video_path)

            # 检查是否有音频流
            probe = ffmpeg.probe(video_path)
            has_audio = any(s.get('codec_type') == 'audio' for s in probe.get('streams', []))

            # 根据字幕类型选择滤镜
            if subtitle_path.endswith(".ass"):
                # ASS字幕
                subtitle_filter = f"ass={subtitle_path}"
            else:
                # SRT字幕
                subtitle_filter = f"subtitles={subtitle_path}:force_style='{subtitle_config}'"

            # 应用字幕滤镜到视频流
            video_with_subtitles = input_video.video.filter("subtitles", subtitle_path)

            if has_audio:
                # 有音频：保留音频流
                output = ffmpeg.output(
                    video_with_subtitles,
                    input_video.audio,
                    str(actual_output),
                    **{
                        "c:v": "libx264",
                        "preset": "medium",
                        "crf": 23,
                        "c:a": "copy",
                    }
                )
            else:
                # 无音频：只有视频流
                output = (
                    video_with_subtitles
                    .output(str(actual_output), **{
                        "c:v": "libx264",
                        "preset": "medium",
                        "crf": 23,
                    })
                )

            output.run(overwrite_output=True, quiet=True)

            # 如果使用了临时文件，替换原文件
            if needs_temp_file:
                shutil.move(str(actual_output), str(output_path))
                logger.info(f"临时文件已替换: {actual_output} -> {output_path}")

            logger.info(f"字幕已烧录: {output_path}")
            return str(output_path)

        except FFmpegError as e:
            logger.error(f"字幕烧录失败: {e}")
            raise

    def _get_subtitle_ffmpeg_config(self, style: str) -> str:
        """获取FFmpeg字幕配置.

        Args:
            style: 样式名称

        Returns:
            FFmpeg force_style配置字符串
        """
        # 默认样式配置（使用中文字体）
        default_styles = {
            "large_bold": {
                "font": "Noto Sans CJK SC",
                "size": 80,
                "color": "white",
                "outline": 3,
                "outline_color": "black",
            },
            "highlight": {
                "font": "Noto Sans CJK SC",
                "size": 90,
                "color": "#FFD700",
                "outline": 3,
                "outline_color": "black",
            },
            "normal": {
                "font": "Noto Sans CJK SC",
                "size": 70,
                "color": "white",
                "outline": 2,
                "outline_color": "black",
            },
        }

        styles = default_styles

        if style not in styles:
            style = "normal"

        config = styles[style]
        font = config.get("font", "Arial")
        size = config.get("size", 70)
        color = config.get("color", "white")
        outline = config.get("outline", 2)
        outline_color = config.get("outline_color", "black")

        # FFmpeg force_style格式
        # FontName,FontSize,PrimaryColour,OutlineColour,BorderStyle,Outline,Shadow
        config_str = (
            f"FontName={font},FontSize={size},PrimaryColour=&H{self._color_to_bgra(color)},"
            f"OutlineColour=&H{self._color_to_bgra(outline_color)},BorderStyle=1,Outline={outline},Shadow=1"
        )

        return config_str

    def _color_to_bgra(self, color: str) -> str:
        """转换颜色为BGRA格式.

        Args:
            color: 颜色名称或hex

        Returns:
            BGRA hex字符串
        """
        color_map = {
            "white": "FFFFFF",
            "black": "000000",
            "red": "0000FF",
            "green": "00FF00",
            "blue": "FF0000",
        }

        if color in color_map:
            return color_map[color]

        if color.startswith("#"):
            hex_color = color[1:]
            if len(hex_color) == 6:
                # RGB to BGR
                r = hex_color[0:2]
                g = hex_color[2:4]
                b = hex_color[4:6]
                return f"{b}{g}{r}"

        return "FFFFFF"
