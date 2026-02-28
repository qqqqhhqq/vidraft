"""Video assembler for combining clips into final Douyin-style video."""

import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Optional

import ffmpeg
from ffmpeg._run import Error as FFmpegError

from src.config import get_settings
from src.processors.subtitle_generator import SubtitleGenerator

logger = logging.getLogger(__name__)


class VideoAssembler:
    """视频组装器 - 使用FFmpeg合成抖音标准视频."""

    def __init__(self):
        """初始化视频组装器."""
        self.settings = get_settings()
        self.subtitle_generator = SubtitleGenerator()

        # 抖音输出规格
        self.douyin_specs = self.settings.douyin.output_specs

    def assemble_from_clips(
        self,
        clip_paths: list[str],
        audio_path: Optional[str] = None,
        output_path: str = "output.mp4",
        enable_subtitles: bool = True,
        shots: Optional[list[dict]] = None,
    ) -> str:
        """从视频片段组装最终视频.

        Args:
            clip_paths: 视频片段路径列表
            audio_path: 音频文件路径（可选）
            output_path: 输出视频路径
            enable_subtitles: 是否添加字幕
            shots: 镜头列表（用于生成字幕）

        Returns:
            输出视频路径
        """
        logger.info(f"开始组装视频: {len(clip_paths)}个片段")

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            # 步骤1: 拼接视频片段
            temp_concat = self._concat_clips(clip_paths)

            # 步骤2: 添加音频
            temp_with_audio = self._add_audio(temp_concat, audio_path) if audio_path else temp_concat

            # 步骤3: 添加字幕
            if enable_subtitles and shots:
                final_output = self._add_subtitles(temp_with_audio, shots, str(output_path))
            else:
                # 步骤4: 调整为抖音规格
                final_output = self._normalize_for_douyin(temp_with_audio, str(output_path))

            logger.info(f"视频组装完成: {final_output}")
            return final_output

        except Exception as e:
            # 改进错误信息
            import traceback
            error_details = traceback.format_exc()
            logger.error(f"视频组装失败: {e}\n{error_details}")

            # 检查是否是FFmpeg错误
            if "ffmpeg" in str(e).lower() or e.__class__.__name__ == "FFmpegError":
                logger.error("FFmpeg错误详情:")
                if hasattr(e, 'stderr'):
                    logger.error(e.stderr.decode('utf-8'))
                elif hasattr(e, 'stdout'):
                    logger.error(e.stdout.decode('utf-8'))

            raise

    def _concat_clips(self, clip_paths: list[str]) -> str:
        """拼接视频片段.

        Args:
            clip_paths: 视频片段路径列表

        Returns:
            拼接后的视频路径
        """
        # 创建临时目录
        temp_dir = Path(tempfile.mkdtemp())

        # 创建concat列表文件
        concat_file = temp_dir / "concat.txt"
        with open(concat_file, "w") as f:
            for clip_path in clip_paths:
                # 使用绝对路径
                abs_path = Path(clip_path).resolve()
                f.write(f"file '{abs_path}'\n")

        # 输出路径
        output_path = temp_dir / "concat.mp4"

        # 使用FFmpeg concat协议
        try:
            (
                ffmpeg
                .input(str(concat_file), format="concat", safe=0)
                .output(
                    str(output_path),
                    c="copy",  # 复制编码，不重新编码
                )
                .run(overwrite_output=True, capture_stdout=True, capture_stderr=True)
            )

            logger.info(f"视频片段拼接完成: {output_path}")
            return str(output_path)

        except FFmpegError as e:
            logger.error(f"视频拼接失败: {e}")
            # 尝试备用方法：重新编码拼接
            return self._concat_with_reencoding(clip_paths)

    def _concat_with_reencoding(self, clip_paths: list[str]) -> str:
        """重新编码拼接（备用方法）.

        Args:
            clip_paths: 视频片段路径列表

        Returns:
            拼接后的视频路径
        """
        logger.warning("使用重新编码方法拼接视频")

        temp_dir = Path(tempfile.mkdtemp())
        output_path = temp_dir / "concat.mp4"

        # 依次拼接视频
        inputs = [ffmpeg.input(path) for path in clip_paths]

        # 使用concat滤镜 - v=1, a=1（视频和音频流都保留）
        try:
            joined = ffmpeg.concat(*inputs, v=1, a=1)

            out, err = joined.output(str(output_path)).run(
                overwrite_output=True,
                capture_stdout=True,
                capture_stderr=True
            )
        except FFmpegError as e:
            error_msg = e.stderr.decode('utf-8') if hasattr(e, 'stderr') else str(e)
            logger.error(f"重新编码拼接失败: {error_msg}")

            # 尝试备用方法：逐个合并
            logger.warning("尝试逐个合并视频片段")
            return self._merge_videos_sequentially(clip_paths, str(output_path))

        return str(output_path)

    def _add_audio(self, video_path: str, audio_path: str) -> str:
        """添加音频到视频.

        Args:
            video_path: 视频文件路径
            audio_path: 音频文件路径

        Returns:
            添加音频后的视频路径
        """
        temp_dir = Path(tempfile.mkdtemp())
        output_path = temp_dir / "with_audio.mp4"

        try:
            input_video = ffmpeg.input(video_path)
            input_audio = ffmpeg.input(audio_path)

            # 混合音频（保留视频原音 + 添加新音频）
            # 或者替换音频（只用新音频）

            # 这里使用替换音频
            output = ffmpeg.output(
                input_video.video,
                input_audio.audio,
                str(output_path),
                vcodec="copy",
                acodec="aac",
                audio_bitrate="128k",
            )

            output.run(overwrite_output=True, quiet=True)

            logger.info(f"音频添加完成: {output_path}")
            return str(output_path)

        except FFmpegError as e:
            logger.error(f"添加音频失败: {e}")
            raise

    def _add_subtitles(
        self,
        video_path: str,
        shots: list[dict],
        output_path: str,
    ) -> str:
        """添加字幕到视频.

        Args:
            video_path: 视频文件路径
            shots: 镜头列表
            output_path: 输出视频路径

        Returns:
            添加字幕后的视频路径
        """
        temp_dir = Path(tempfile.mkdtemp())

        # 生成字幕文件
        subtitle_file = temp_dir / "subtitles.ass"
        self.subtitle_generator.generate_ass(shots, str(subtitle_file))

        # 先烧录字幕到临时文件
        temp_with_subs = temp_dir / "with_subtitles.mp4"
        result = self.subtitle_generator.burn_subtitles(
            video_path,
            str(subtitle_file),
            str(temp_with_subs),
        )

        # 调整为抖音规格（现在result和output_path不同，可以安全调用）
        return self._normalize_for_douyin(result, output_path)

    def _normalize_for_douyin(self, video_path: str, output_path: str) -> str:
        """将视频调整为抖音标准规格.

        Args:
            video_path: 输入视频路径
            output_path: 输出视频路径

        Returns:
            调整后的视频路径
        """
        import shutil

        # 如果输入输出路径相同，FFmpeg无法原地编辑，需要使用临时文件
        actual_output = output_path
        needs_temp_file = (Path(video_path).resolve() == Path(output_path).resolve())

        if needs_temp_file:
            # 创建临时文件
            temp_dir = Path(tempfile.gettempdir())
            actual_output = str(temp_dir / f"normalize_{Path(output_path).name}")

        try:
            # 先探测视频流信息
            probe = ffmpeg.probe(video_path)
            has_audio = False

            if 'streams' in probe:
                for stream in probe['streams']:
                    if stream.get('codec_type') == 'audio':
                        has_audio = True
                        break

            logger.info(f"视频探测结果 - 有音频: {has_audio}")

            input_video = ffmpeg.input(video_path)

            # 基本参数
            output_params = {
                "c:v": self.douyin_specs.codec,
                "preset": self.douyin_specs.preset,
                "crf": self.douyin_specs.crf,
                "movflags": self.douyin_specs.movflags,
                "f": self.douyin_specs.format,
            }

            # 只有在有音频时才添加音频参数
            if has_audio:
                output_params["c:a"] = self.douyin_specs.audio_codec
                output_params["b:a"] = self.douyin_specs.audio_bitrate
                logger.info("使用音频编码参数")
            else:
                logger.info("无音频流，跳过音频编码参数")

            # 调整分辨率和帧率
            # 分别处理视频和音频流
            video = input_video.video.filter("scale", size="1080x1920").filter("fps", fps=30)

            if has_audio:
                # 有音频：合并视频和音频流
                output = ffmpeg.output(
                    video,
                    input_video.audio,
                    str(actual_output),
                    **output_params
                )
            else:
                # 无音频：只有视频流
                output = ffmpeg.output(
                    video,
                    str(actual_output),
                    **output_params
                )

            output.run(overwrite_output=True, capture_stdout=True, capture_stderr=True)

            # 如果使用了临时文件，替换原文件
            if needs_temp_file:
                shutil.move(str(actual_output), str(output_path))
                logger.info(f"临时文件已替换: {actual_output} -> {output_path}")

            logger.info(f"视频已调整为抖音规格: {output_path}")
            return str(output_path)

        except FFmpegError as e:
            logger.error(f"调整视频规格失败: {e}")

            # 打印详细错误信息
            if hasattr(e, 'stderr'):
                logger.error(f"FFmpeg stderr: {e.stderr.decode('utf-8')}")
            raise

    def add_transitions(
        self,
        clip_paths: list[str],
        transition_type: str = "fade",
        transition_duration: float = 0.3,
        output_path: str = "output.mp4",
    ) -> str:
        """为视频片段添加转场效果.

        Args:
            clip_paths: 视频片段路径列表
            transition_type: 转场类型 (fade, dissolve, slide)
            transition_duration: 转场时长（秒）
            output_path: 输出视频路径

        Returns:
            添加转场后的视频路径
        """
        logger.info(f"添加转场效果: {transition_type}, {transition_duration}秒")

        temp_dir = Path(tempfile.mkdtemp())

        try:
            if len(clip_paths) < 2:
                logger.warning("只有一个片段，无需添加转场")
                return clip_paths[0]

            # 加载所有视频
            inputs = [ffmpeg.input(path) for path in clip_paths]

            # 依次应用转场
            current_video = inputs[0]

            for i in range(1, len(inputs)):
                next_video = inputs[i]

                # 应用xfade滤镜
                current_video = ffmpeg.filter(
                    [current_video, next_video],
                    "xfade",
                    transition=transition_type,
                    duration=transition_duration,
                    offset=i * 5.0,  # 假设每个片段5秒
                )

            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            current_video.output(str(output_path)).run(overwrite_output=True, quiet=True)

            logger.info(f"转场添加完成: {output_path}")
            return str(output_path)

        except FFmpegError as e:
            logger.error(f"添加转场失败: {e}")
            # 降级到简单拼接
            return self._concat_clips(clip_paths)

    def mix_background_music(
        self,
        video_path: str,
        music_path: str,
        music_volume: float = 0.3,
        output_path: str = "output.mp4",
    ) -> str:
        """混合背景音乐.

        Args:
            video_path: 视频文件路径
            music_path: 背景音乐路径
            music_volume: 音乐音量 (0.0-1.0)
            output_path: 输出视频路径

        Returns:
            混合音频后的视频路径
        """
        logger.info(f"混合背景音乐: 音量={music_volume}")

        try:
            input_video = ffmpeg.input(video_path)
            input_music = ffmpeg.input(music_path)

            # 混合音频
            # amerge滤镜合并音频流
            # volume滤镜调整音量

            mixed_audio = ffmpeg.filter(
                [
                    ffmpeg.filter(input_video.audio, "volume", volume=1.0),
                    ffmpeg.filter(input_music.audio, "volume", volume=music_volume),
                ],
                "amerge",
                inputs=2,
            )

            # 归一化音频
            mixed_audio = ffmpeg.filter(mixed_audio, "loudnorm")

            output = ffmpeg.output(
                input_video.video,
                mixed_audio,
                str(output_path),
                vcodec="copy",
                acodec="aac",
                audio_bitrate="128k",
            )

            output.run(overwrite_output=True, quiet=True)

            logger.info(f"背景音乐混合完成: {output_path}")
            return str(output_path)

        except FFmpegError as e:
            logger.error(f"混合背景音乐失败: {e}")
            # 返回原视频
            return video_path

    def optimize_for_upload(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        target_size_mb: Optional[int] = 200,
    ) -> str:
        """优化视频以便上传（控制文件大小）.

        Args:
            video_path: 输入视频路径
            output_path: 输出视频路径（可选）
            target_size_mb: 目标文件大小（MB）

        Returns:
            优化后的视频路径
        """
        if output_path is None:
            output_path = video_path.replace(".mp4", "_optimized.mp4")

        output_path = Path(output_path)

        # 获取视频时长
        probe = ffmpeg.probe(video_path)
        duration = float(probe["format"]["duration"])

        # 计算需要的比特率
        # bitrate = (target_size * 8) / duration
        target_bitrate = (target_size_mb * 8 * 1024) / duration if duration > 0 else 0

        # 调整CRF以控制大小
        crf = 28  # 较高的CRF值 = 较小的文件

        try:
            input_video = ffmpeg.input(video_path)

            output = input_video.output(
                str(output_path),
                **{
                    "c:v": "libx264",
                    "preset": "medium",
                    "crf": crf,
                    "maxrate": f"{target_bitrate * 0.8}k",
                    "bufsize": f"{target_bitrate}k",
                    "c:a": "aac",
                    "b:a": "96k",
                    "movflags": "+faststart",
                }
            )

            output.run(overwrite_output=True, quiet=True)

            logger.info(f"视频优化完成: {output_path}")
            return str(output_path)

        except FFmpegError as e:
            logger.error(f"视频优化失败: {e}")
            return video_path

    def get_video_info(self, video_path: str) -> dict[str, Any]:
        """获取视频信息.

        Args:
            video_path: 视频文件路径

        Returns:
            视频信息字典
        """
        try:
            probe = ffmpeg.probe(video_path)

            # 视频流信息
            video_stream = None
            audio_stream = None

            for stream in probe["streams"]:
                if stream["codec_type"] == "video" and video_stream is None:
                    video_stream = stream
                elif stream["codec_type"] == "audio" and audio_stream is None:
                    audio_stream = stream

            info = {
                "duration": float(probe["format"]["duration"]),
                "size": int(probe["format"]["size"]),
                "bitrate": int(probe["format"]["bit_rate"]),
            }

            if video_stream:
                info["video"] = {
                    "codec": video_stream["codec_name"],
                    "width": int(video_stream["width"]),
                    "height": int(video_stream["height"]),
                    "fps": eval(video_stream["r_frame_rate"]),
                }

            if audio_stream:
                info["audio"] = {
                    "codec": audio_stream["codec_name"],
                    "sample_rate": int(audio_stream["sample_rate"]),
                    "channels": int(audio_stream["channels"]),
                }

            return info

        except FFmpegError as e:
            logger.error(f"获取视频信息失败: {e}")
            return {}

    def _merge_videos_sequentially(self, clip_paths: list[str], output_path: str) -> str:
        """逐个合并视频片段（备用方法）.

        Args:
            clip_paths: 视频片段路径列表
            output_path: 输出视频路径

        Returns:
            合并后的视频路径
        """
        logger.info(f"逐个合并{len(clip_paths)}个视频片段")

        if not clip_paths:
            raise ValueError("没有视频片段可合并")

        if len(clip_paths) == 1:
            return clip_paths[0]

        # 从第一个开始
        current = clip_paths[0]

        # 逐个添加
        for i, next_clip in enumerate(clip_paths[1:], 1):
            logger.info(f"合并片段 {i}/{len(clip_paths)-1}")
            temp_output = Path(output_path).parent / f"temp_{i}.mp4"

            try:
                # 使用concat demuxer合并两个视频
                concat_file = Path(temp_output).parent / "concat.txt"
                with open(concat_file, "w") as f:
                    f.write(f"file '{Path(current).resolve()}'\n")
                    f.write(f"file '{Path(next_clip).resolve()}'\n")

                (
                    ffmpeg
                    .input(str(concat_file), format="concat", safe=0)
                    .output(str(temp_output), c="copy")
                    .run(overwrite_output=True, capture_stdout=True, capture_stderr=True)
                )

                # 更新current为刚生成的文件
                current = str(temp_output)

            except Exception as e:
                logger.error(f"合并片段{i}失败: {e}")
                # 继续使用当前结果

        # 最终输出
        import shutil
        shutil.move(current, output_path)
        logger.info(f"逐个合并完成: {output_path}")
        return str(output_path)
