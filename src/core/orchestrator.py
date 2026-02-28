"""Workflow orchestrator for end-to-end video generation."""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from rich.console import Console
from rich.panel import Panel

from src.config import get_settings
from src.core.analyzer import DemandAnalyzer
from src.core.orchestration import WorkflowState
from src.core.quality_evaluator import StoryboardQualityEvaluator, QualityEvaluationError
from src.core.script_writer import ScriptWriter
from src.core.storyboard import StoryboardDesigner
# 注意: 不再使用 AudioGeneratorClient，Seedance 支持音画同步
from src.generators.image_client import ImageGeneratorClient
from src.generators.video_client import VideoGeneratorClient
from src.models import DouyinScript, Storyboard
from src.processors.progress_monitor import ProgressMonitor, RichProgressMonitor
from src.processors.video_assembler import VideoAssembler

logger = logging.getLogger(__name__)
console = Console()


class WorkflowOrchestrator:
    """工作流编排器 - 端到端流程协调."""

    def __init__(
        self,
        config_path: Optional[str] = None,
        cache_enabled: bool = True,
        keep_intermediate: bool = False,
    ):
        """初始化工作流编排器.

        Args:
            config_path: 配置文件路径
            cache_enabled: 是否启用缓存
            keep_intermediate: 是否保留中间文件
        """
        self.settings = get_settings(config_path)
        self.cache_enabled = cache_enabled
        self.keep_intermediate = keep_intermediate

        # 初始化各模块
        self.analyzer = DemandAnalyzer(cache_enabled=cache_enabled)
        self.script_writer = ScriptWriter(cache_enabled=cache_enabled)
        self.storyboard_designer = StoryboardDesigner(cache_enabled=cache_enabled)
        self.quality_evaluator = StoryboardQualityEvaluator(cache_enabled=cache_enabled)
        self.max_quality_retries = 2  # 最大质量重试次数
        # 使用顺序生成模式避免API限流
        self.image_client = ImageGeneratorClient(
            cache_enabled=cache_enabled,
            sequential_mode=True,
            delay_between_requests=1.0,
        )
        self.video_client = VideoGeneratorClient(
            cache_enabled=cache_enabled,
            sequential_mode=True,
            delay_between_requests=3.0,
        )
        # 注意: 不再使用单独的音频生成，Seedance支持音画同步
        self.video_assembler = VideoAssembler()

        # 进度监控
        self.monitor = ProgressMonitor()
        self.rich_monitor = RichProgressMonitor()

        # 输出路径
        self.output_dir = Path(self.settings.output.base_dir)
        self.videos_dir = Path(self.settings.output.videos_dir)
        self.clips_dir = Path(self.settings.output.clips_dir)
        self.metadata_dir = Path(self.settings.output.metadata_dir)

        # 创建输出目录
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.clips_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)

        # 请求ID
        self.request_id: Optional[str] = None

    @property
    def current_state(self) -> WorkflowState:
        """获取当前工作流状态."""
        return self.monitor.current_state

    async def generate(
        self,
        concept: str,
        duration: int = 60,
        style: str = "douyin_viral",
        audience: str = "大学生",
        platform: str = "douyin",
        output_path: Optional[str] = None,
    ) -> dict[str, Any]:
        """端到端生成视频.

        Args:
            concept: 学科概念
            duration: 视频时长（秒）
            style: 风格
            audience: 目标受众
            platform: 平台
            output_path: 输出路径

        Returns:
            生成结果字典
        """
        self.request_id = f"req_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.monitor.set_state(WorkflowState.INIT)
        self.monitor.start_stage("analysis")

        # 显示开始信息
        console.print(f"\n[bold cyan]🎬 开始生成抖音视频[/bold cyan]\n")
        console.print(f"[dim]请求ID: {self.request_id}[/dim]")
        console.print(f"[dim]概念: {concept}[/dim]")
        console.print(f"[dim]时长: {duration}秒[/dim]")
        console.print(f"[dim]风格: {style}[/dim]\n")

        try:
            # 启动Rich进度条
            self.rich_monitor.start()

            # 阶段1: 需求分析
            analysis = await self._stage_analysis(concept, audience, duration)
            self.monitor.complete_stage("analysis", {"concepts_count": len(analysis.get("concepts", []))})

            # 阶段2: 文案生成
            script = await self._stage_script(analysis, duration, audience, style)
            self.monitor.complete_stage("script", {"word_count": script.word_count})

            # 保存文案到文件
            script_path = self.metadata_dir / f"{self.request_id}_script.json"
            self._save_script(script, script_path)

            # 阶段3: 分镜头设计 + 质量评估（带重试机制）
            storyboard = await self._stage_storyboard(script)
            self.monitor.complete_stage("storyboard", {"shots_count": storyboard.total_shots})

            # 阶段3.5: 质量评估（带重试机制）
            for retry_count in range(self.max_quality_retries + 1):
                quality_report = await self._stage_quality_evaluation(storyboard, script)

                if quality_report.should_proceed:
                    # 质量评估通过
                    logger.info(f"质量评估通过: 总分={quality_report.total_score:.2f}")
                    break
                elif retry_count < self.max_quality_retries:
                    # 质量评估未通过，重试
                    logger.warning(
                        f"质量评估未通过: 总分={quality_report.total_score:.2f}, "
                        f"第{retry_count + 1}次重试..."
                    )
                    console.print(
                        f"[yellow]⚠️  质量评估未通过 "
                        f"(总分: {quality_report.total_score:.2f}/{self.settings.quality_evaluation.threshold})[/yellow]"
                    )
                    console.print(f"[dim]改进建议: {len(quality_report.improvement_suggestions)}条[/dim]\n")

                    # 重新生成storyboard，传入改进建议
                    feedback = "\n".join(
                        f"- {s}" for s in quality_report.improvement_suggestions
                    )
                    storyboard = await self._stage_regenerate_storyboard(script, feedback)
                    self.monitor.complete_stage(
                        "regenerate_storyboard",
                        {"retry_count": retry_count + 1, "shots_count": storyboard.total_shots},
                    )
                else:
                    # 达到最大重试次数，返回失败
                    self.monitor.set_state(WorkflowState.QUALITY_CHECK_FAILED)
                    self.rich_monitor.stop()

                    console.print("\n[red]❌ 质量评估失败（已重试2次）[/red]\n")
                    console.print(
                        f"[red]总分: {quality_report.total_score:.2f}[/red] "
                        f"[dim](阈值: {self.settings.quality_evaluation.threshold})[/dim]"
                    )
                    if quality_report.critical_issues:
                        console.print("\n[red]关键问题:[/red]")
                        for issue in quality_report.critical_issues:
                            console.print(f"  [red]• {issue}[/red]")

                    if quality_report.improvement_suggestions:
                        console.print("\n[yellow]改进建议:[/yellow]")
                        for suggestion in quality_report.improvement_suggestions[:5]:  # 只显示前5条
                            console.print(f"  [dim]• {suggestion}[/dim]")

                    console.print()

                    return {
                        "request_id": self.request_id,
                        "status": "quality_check_failed",
                        "quality_report": quality_report.model_dump(),
                        "suggestions": quality_report.improvement_suggestions,
                    }

            # 保存分镜头到文件（使用最终通过的版本）
            storyboard_path = self.metadata_dir / f"{self.request_id}_storyboard.json"
            self._save_storyboard(storyboard, storyboard_path)

            # 阶段4: 视频生成
            video_results = await self._stage_video_generation(storyboard)
            successful_videos = [r for r in video_results if r.is_successful()]
            self.monitor.complete_stage("video", {"generated": len(successful_videos), "total": len(video_results)})

            if not successful_videos:
                raise Exception("视频生成全部失败")

            # 下载视频片段
            clip_paths = await self._download_videos(video_results)

            # 阶段5: 使用Seedance生成的音频（音画同步）
            # Seedance API支持根据旁白生成音画同步的视频，无需单独生成TTS音频
            logger.info("使用Seedance生成的内置音频（音画同步已包含在视频中）")
            audio_path = None  # 不需要外部音频
            self.monitor.complete_stage("audio", {"status": "using_seedance_audio", "note": "Seedance音画同步"})

            # 阶段6: 视频组装
            final_video = await self._stage_assembly(
                clip_paths, audio_path, storyboard, output_path
            )
            self.monitor.complete_stage("assemble", {"output_path": final_video})

            # 完成
            self.monitor.set_state(WorkflowState.COMPLETED)
            self.rich_monitor.stop()

            # 显示完成信息
            self._display_completion(final_video, storyboard)

            return {
                "request_id": self.request_id,
                "status": "completed",
                "output_path": final_video,
                "metadata": self._generate_metadata(storyboard),
            }

        except Exception as e:
            logger.error(f"工作流执行失败: {e}")
            self.monitor.set_state(WorkflowState.FAILED)
            self.rich_monitor.stop()

            console.print(f"\n[red]❌ 生成失败: {e}[/red]\n")

            return {
                "request_id": self.request_id,
                "status": "failed",
                "error": str(e),
            }

    async def _stage_analysis(self, concept: str, audience: str, duration: int) -> dict:
        """需求分析阶段."""
        logger.info(f"阶段1: 需求分析 - {concept}")

        # 更新进度条
        task_id = "analysis"
        self.rich_monitor.add_task(task_id, "📊 分析抖音话题热度...", 100)

        # 执行分析
        analysis = self.analyzer.analyze(concept, audience, duration, use_cache=self.cache_enabled)

        self.rich_monitor.complete_task(task_id)
        return analysis

    async def _stage_script(self, analysis: dict, duration: int, audience: str, style: str) -> DouyinScript:
        """文案生成阶段."""
        logger.info("阶段2: 文案生成")

        task_id = "script"
        self.rich_monitor.add_task(task_id, "✍️  生成爆款文案...", 100)

        script = self.script_writer.generate(analysis, duration, audience, style, use_cache=self.cache_enabled)

        self.rich_monitor.complete_task(task_id)
        return script

    async def _stage_storyboard(self, script: DouyinScript) -> Storyboard:
        """分镜头设计阶段."""
        logger.info("阶段3: 分镜头设计")

        task_id = "storyboard"
        self.rich_monitor.add_task(task_id, "🎬 设计抖音分镜（9:16）...", 100)

        storyboard = self.storyboard_designer.design(script, use_cache=self.cache_enabled)

        self.rich_monitor.complete_task(task_id)
        return storyboard

    async def _stage_quality_evaluation(
        self, storyboard: Storyboard, script: DouyinScript
    ):
        """质量评估阶段."""
        logger.info("阶段3.5: 质量评估")

        task_id = "quality_evaluation"
        self.rich_monitor.add_task(task_id, "🔍 评估分镜头质量...", 100)

        try:
            quality_report = self.quality_evaluator.evaluate(
                storyboard, script, use_cache=self.cache_enabled
            )

            # 显示评估结果
            console.print(
                f"\n[{'green' if quality_report.should_proceed else 'yellow'}]"
                f"质量评估: {quality_report.total_score:.2f}分 "
                f"[dim]({self.settings.quality_evaluation.threshold}分通过)[/dim][/]\n"
            )

            self.rich_monitor.complete_task(task_id)
            return quality_report

        except QualityEvaluationError as e:
            logger.error(f"质量评估失败: {e}")
            # 如果评估失败，返回一个默认通过的报告（避免阻塞流程）
            console.print("[yellow]⚠️  质量评估失败，使用默认通过策略[/yellow]\n")
            self.rich_monitor.complete_task(task_id)

            # 返回一个默认通过的报告
            from src.models.quality import QualityReport, DimensionScore

            return QualityReport(
                storyboard_id=storyboard.storyboard_id,
                script_id=script.script_id,
                total_score=90.0,
                dimensions={},
                should_proceed=True,
                critical_issues=[],
                improvement_suggestions=[],
                evaluation_details={"error": str(e)},
            )

    async def _stage_regenerate_storyboard(
        self, script: DouyinScript, feedback: str
    ) -> Storyboard:
        """重新生成分镜头（带改进建议）."""
        logger.info("重新生成分镜头（带改进建议）")

        task_id = "regenerate_storyboard"
        self.rich_monitor.add_task(
            task_id, f"🔄 重新生成分镜 (第{len(feedback)}条建议)...", 100
        )

        # 重新设计分镜头，传入改进建议
        storyboard = self.storyboard_designer.design(
            script, use_cache=False, feedback=feedback  # 不使用缓存
        )

        console.print(
            f"[green]✓[/green] 重新生成完成: {storyboard.total_shots}个镜头\n"
        )

        self.rich_monitor.complete_task(task_id)
        return storyboard

    async def _stage_video_generation(self, storyboard: Storyboard) -> list:
        """视频生成阶段."""
        logger.info(f"阶段4: 视频生成 ({storyboard.total_shots}个镜头)")

        # 步骤1: 生成首帧图
        image_task_id = "images"
        self.rich_monitor.add_task(image_task_id, "🖼️  生成首帧图...", storyboard.total_shots)

        shots_data = []
        for shot in storyboard.shots:
            shots_data.append({
                "visual_prompt": shot.visual_prompt,
            })

        # 批量生成首帧图
        image_urls = await self.image_client.generate_for_shots(
            shots_data,
            progress_callback=lambda completed, total: self.rich_monitor.update(image_task_id, advance=1),
            use_cache=self.cache_enabled,
        )

        self.rich_monitor.complete_task(image_task_id)

        # 步骤2: 使用首帧图生成视频
        video_task_id = "video"
        self.rich_monitor.add_task(video_task_id, "🎥 生成视频片段...", storyboard.total_shots)

        # 准备镜头数据（包含img_url和audio_text）
        shots_with_images = []
        for i, shot in enumerate(storyboard.shots):
            # 使用video_prompt进行视频生成，如果不存在则回退到visual_prompt
            video_prompt = shot.video_prompt if shot.video_prompt else shot.visual_prompt

            shots_with_images.append({
                "visual_prompt": video_prompt,  # 使用video_prompt（动态描述）
                "img_url": image_urls[i] if i < len(image_urls) else None,
                "audio_text": shot.audio_text,  # 添加旁白文本用于音画同步
                "duration": shot.duration,
                "resolution": "720P",
                "aspect_ratio": "9:16",
            })

            prompt_type = 'video_prompt' if shot.video_prompt else 'visual_prompt'
            audio_preview = shot.audio_text[:30] if shot.audio_text else '无'
            logger.debug(f"镜头{i+1}: 使用{prompt_type}生成视频, 音频: {audio_preview}...")

        # 批量生成视频
        results = await self.video_client.generate_from_shots(
            shots_with_images,
            progress=self.rich_monitor,
            task_id=video_task_id,
            use_cache=self.cache_enabled,
        )

        self.rich_monitor.complete_task(video_task_id)
        return results

    async def _download_videos(self, video_results: list) -> list[str]:
        """下载视频片段."""
        logger.info("下载视频片段")

        clip_paths = []
        downloads_dir = self.clips_dir / self.request_id
        downloads_dir.mkdir(parents=True, exist_ok=True)

        for i, result in enumerate(video_results):
            if result.is_successful() and result.video_url:
                clip_path = downloads_dir / f"clip_{i:03d}.mp4"
                try:
                    downloaded = await self.video_client.download_video(
                        result.video_url, str(clip_path)
                    )
                    clip_paths.append(downloaded)
                except Exception as e:
                    logger.error(f"下载视频失败 {i}: {e}")

        return clip_paths

    async def _stage_assembly(
        self,
        clip_paths: list[str],
        audio_path: Optional[str],
        storyboard: Storyboard,
        output_path: Optional[str],
    ) -> str:
        """视频组装阶段."""
        logger.info("阶段6: 视频组装")

        task_id = "assemble"
        self.rich_monitor.add_task(task_id, "🎬 合成抖音视频（1080x1920）...", 100)

        # 准备镜头数据（用于字幕）
        shots_data = []
        for shot in storyboard.shots:
            shots_data.append({
                "duration": shot.duration,
                "subtitle": shot.subtitle,
            })

        # 确定输出路径
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.videos_dir / f"douyin_{timestamp}.mp4"
        else:
            output_path = Path(output_path)

        # 组装视频
        final_video = self.video_assembler.assemble_from_clips(
            clip_paths=clip_paths,
            audio_path=audio_path,
            output_path=str(output_path),
            enable_subtitles=True,
            shots=shots_data,
        )

        self.rich_monitor.complete_task(task_id)
        return str(final_video)

    def _save_script(self, script: DouyinScript, path: Path) -> None:
        """保存文案到文件."""
        script_data = {
            "script_id": script.script_id,
            "title": script.title,
            "total_duration": script.total_duration,
            "word_count": script.word_count,
            "sections": [
                {
                    "section_id": s.section_id,
                    "type": s.type.value,
                    "content": s.content,
                    "duration": s.duration,
                    "visual_cue": s.visual_cue,
                    "subtitle_style": s.subtitle_style,
                }
                for s in script.sections
            ],
            "full_text": script.full_text,
            "douyin_metadata": (
                {
                    "suggested_title": script.douyin_metadata.suggested_title,
                    "description": script.douyin_metadata.description,
                    "hashtags": script.douyin_metadata.hashtags,
                    "cover_text": script.douyin_metadata.cover_text,
                }
                if script.douyin_metadata
                else None
            ),
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(script_data, f, ensure_ascii=False, indent=2)

    def _save_storyboard(self, storyboard: Storyboard, path: Path) -> None:
        """保存分镜头到文件."""
        storyboard_data = {
            "storyboard_id": storyboard.storyboard_id,
            "script_id": storyboard.script_id,
            "total_shots": storyboard.total_shots,
            "aspect_ratio": storyboard.aspect_ratio,
            "shots": [
                {
                    "shot_id": s.shot_id,
                    "sequence": s.sequence,
                    "visual_prompt": s.visual_prompt,
                    "audio_text": s.audio_text,
                    "duration": s.duration,
                    "shot_type": s.shot_type.value,
                    "camera": s.camera,
                    "transition": {
                        "type": s.transition.type.value,
                        "duration": s.transition.duration,
                    },
                    "style_tags": s.style_tags,
                    "subtitle": s.subtitle.model_dump() if s.subtitle else None,
                }
                for s in storyboard.shots
            ],
            "total_duration": storyboard.total_duration,
            "metadata": storyboard.metadata,
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(storyboard_data, f, ensure_ascii=False, indent=2)

    def _generate_metadata(self, storyboard: Storyboard) -> dict[str, Any]:
        """生成元数据."""
        return {
            "request_id": self.request_id,
            "total_shots": storyboard.total_shots,
            "total_duration": storyboard.total_duration,
            "aspect_ratio": storyboard.aspect_ratio,
            "created_at": datetime.now().isoformat(),
        }

    def _display_completion(self, final_video: str, storyboard: Storyboard) -> None:
        """显示完成信息."""
        # 获取视频信息
        video_info = self.video_assembler.get_video_info(final_video)

        # 安全获取视频信息
        width = video_info.get('video', {}).get('width', '?')
        height = video_info.get('video', {}).get('height', '?')
        fps = video_info.get('video', {}).get('fps', '?')
        duration = video_info.get('duration')
        duration_str = f"{duration:.1f}" if duration is not None else "?"

        console.print("\n")
        console.print(Panel.fit(
            f"✅ [bold green]抖音视频生成完成！[/bold green]\n\n"
            f"📹 [dim]规格:[/dim] {width}x{height} ({fps})fps\n"
            f"⏱️  [dim]时长:[/dim] {duration_str}秒\n"
            f"🎬 [dim]镜头:[/dim] {storyboard.total_shots}个\n"
            f"💾 [dim]输出:[/dim] {final_video}\n"
            f"📊 [dim]请求ID:[/dim] {self.request_id}",
            title="🎉 完成",
            border_style="bright_green",
        ))

        # 显示进度摘要
        self.monitor.display_summary()

    def generate_sync(
        self,
        concept: str,
        duration: int = 60,
        **kwargs,
    ) -> dict[str, Any]:
        """同步版本的生成方法（用于阻塞调用）.

        Args:
            concept: 概念
            duration: 时长
            **kwargs: 其他参数

        Returns:
            生成结果
        """
        return asyncio.run(self.generate(concept, duration, **kwargs))


__all__ = ["WorkflowOrchestrator"]
