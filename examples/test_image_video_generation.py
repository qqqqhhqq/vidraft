"""测试图片生成和视频生成."""

import asyncio
import json
import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule

from src.config import get_settings
from src.generators.image_client import ImageGeneratorClient
from src.generators.video_client import VideoGeneratorClient
from src.models import Storyboard

# 设置日志
console = Console()
logging.basicConfig(
    level="INFO",
    format="%(message)s",
    handlers=[RichHandler(console=console, rich_tracebacks=True)],
)

logger = logging.getLogger(__name__)


def load_storyboard_from_json(file_path: str) -> Storyboard:
    """从JSON文件加载分镜头数据."""
    from src.models import Shot, ShotType, Transition, TransitionType, SubtitleStyle, Storyboard

    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)

    # 处理嵌套结构（test_case, script, storyboard）
    storyboard_data = data.get("storyboard", data)

    # 解析镜头
    shots = []
    for shot_data in storyboard_data.get("shots", []):
        # 解析转场
        trans_data = shot_data.get("transition", {})
        transition = Transition(
            type=TransitionType(trans_data.get("type", "cut")),
            duration=float(trans_data.get("duration", 0.2)),
        )

        # 解析字幕
        subtitle = None
        if shot_data.get("subtitle"):
            sub = shot_data["subtitle"]
            subtitle = SubtitleStyle(
                text=sub.get("text", ""),
                style=sub.get("style", "normal"),
                animation=sub.get("animation"),
            )

        shot = Shot(
            shot_id=shot_data["shot_id"],
            sequence=shot_data["sequence"],
            visual_prompt=shot_data["visual_prompt"],
            video_prompt=shot_data.get("video_prompt"),
            audio_text=shot_data.get("audio_text", ""),
            duration=float(shot_data["duration"]),
            shot_type=ShotType(shot_data["shot_type"]),
            camera=shot_data.get("camera", "eye_level"),
            transition=transition,
            style_tags=shot_data.get("style_tags", []),
            subtitle=subtitle,
        )
        shots.append(shot)

    # 构建Storyboard对象
    storyboard = Storyboard(
        storyboard_id=storyboard_data.get("storyboard_id", "unknown"),
        script_id=storyboard_data.get("script_id", "unknown"),
        total_shots=storyboard_data.get("total_shots", len(shots)),
        aspect_ratio=storyboard_data.get("aspect_ratio", "9:16"),
        shots=shots,
        total_duration=storyboard_data.get("total_duration", sum(s.duration for s in shots)),
        metadata=storyboard_data.get("metadata", {}),
    )

    return storyboard


async def main():
    """主函数."""
    # 加载分镜头数据
    storyboard_file = "outputs/storyboard_test/认知失调_大学生_15s_storyboard.json"

    console.print(f"\n[bold cyan]🎬 图片生成和视频生成测试[/bold cyan]\n")
    console.print(f"[dim]分镜头文件: {storyboard_file}[/dim]\n")

    # 加载分镜头
    try:
        storyboard = load_storyboard_from_json(storyboard_file)
        console.print(f"[green]✓ 分镜头加载完成[/green]")
        console.print(f"  分镜头ID: {storyboard.storyboard_id}")
        console.print(f"  镜头数量: {storyboard.total_shots}")
        console.print(f"  总时长: {storyboard.total_duration}秒\n")
    except Exception as e:
        console.print(f"[red]✗ 加载分镜头失败: {e}[/red]")
        return

    settings = get_settings()
    console.print(Panel.fit(
        f"[bold]配置信息[/bold]\n\n"
        f"API提供商: {getattr(settings, 'api_provider', 'volcengine')}\n"
        f"视频模型: {settings.volcengine.video_model if hasattr(settings, 'volcengine') else 'N/A'}\n"
        f"图片生成: 启用\n"
        f"视频生成: 启用\n"
        f"提示词优化: 启用\n"
        f"缓存: {'启用' if settings.cache.enabled else '禁用'}",
        title="⚙️ 配置",
        border_style="blue",
    ))

    # ==================== 阶段1: 图片生成 ====================
    console.print(f"\n{Rule(style='bold cyan')}")
    console.print(f"[bold yellow]🖼️  阶段1: 生成首帧图[/bold yellow]\n")

    # 使用顺序生成模式避免API限流
    image_client = ImageGeneratorClient(
        cache_enabled=True,
        sequential_mode=True,
        delay_between_requests=1.0,  # 图片生成间隔1秒
    )
    console.print("[dim]使用顺序生成模式（避免API限流）[/dim]\n")

    # 准备图片生成任务
    image_tasks = []
    for i, shot in enumerate(storyboard.shots):
        image_tasks.append({
            "visual_prompt": shot.visual_prompt,  # 使用 visual_prompt 生成静态图片
        })

    # 显示前3个镜头的提示词
    console.print("[bold]前3个镜头的图片生成提示词:[/bold]")
    for i in range(min(3, len(image_tasks))):
        console.print(f"\n[cyan]镜头{i+1}:[/cyan]")
        prompt_preview = image_tasks[i]["visual_prompt"][:100] + "..." if len(image_tasks[i]["visual_prompt"]) > 100 else image_tasks[i]["visual_prompt"]
        console.print(f"  {prompt_preview}")

    console.print(f"\n[dim]开始生成 {len(image_tasks)} 张首帧图...[/dim]\n")

    try:
        # 使用 generate_for_shots 方法（返回图片URL列表）
        async def progress_callback(completed: int, total: int):
            print(f"[dim]进度: {completed}/{total}[/dim]", end="\r")

        image_urls = await image_client.generate_for_shots(
            image_tasks,
            progress_callback=progress_callback,
            use_cache=True,
        )
        print("")  # 换行

        # 统计结果
        successful_count = sum(1 for url in image_urls if url is not None)
        console.print(f"[green]✓ 图片生成完成: {successful_count}/{len(image_tasks)} 成功[/green]")

        # 显示图片URL
        console.print(f"\n[bold]生成的图片URL:[/bold]")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("序号", style="dim", width=6)
        table.add_column("状态", width=8)
        table.add_column("图片URL", width=60)

        for i, url in enumerate(image_urls):
            if url:
                table.add_row(
                    f"{i+1}",
                    "[green]✓[/green]",
                    url[:80] + "..." if url and len(url) > 80 else url
                )
            else:
                table.add_row(
                    f"{i+1}",
                    "[red]✗[/red]",
                    "生成失败"
                )

        console.print(table)

        if successful_count == 0:
            console.print(f"\n[red]✗ 所有图片生成失败，跳过视频生成[/red]")
            return

        # ==================== 阶段2: 视频生成 ====================
        console.print(f"\n{Rule(style='bold cyan')}")
        console.print(f"[bold yellow]🎥 阶段2: 生成视频片段[/bold yellow]\n")

        # 使用顺序生成模式避免API限流
        video_client = VideoGeneratorClient(
            cache_enabled=True,
            sequential_mode=True,
            delay_between_requests=3.0,  # 视频生成间隔3秒
        )
        console.print("[dim]使用顺序生成模式（避免API限流）[/dim]\n")

        # 准备视频生成任务
        video_tasks = []
        for i, shot in enumerate(storyboard.shots):
            video_tasks.append({
                "visual_prompt": shot.video_prompt if shot.video_prompt else shot.visual_prompt,
                "img_url": image_urls[i] if i < len(image_urls) else None,
                "audio_text": shot.audio_text,
                "duration": shot.duration,
                "resolution": "720P",
                "aspect_ratio": "9:16",
            })

        # 显示前3个镜头的视频生成信息
        console.print("[bold]前3个镜头的视频生成信息:[/bold]")
        for i in range(min(3, len(video_tasks))):
            console.print(f"\n[cyan]镜头{i+1}:[/cyan]")
            task = video_tasks[i]
            console.print(f"  画面: {task['visual_prompt'][:80]}...")
            console.print(f"  首帧图: {'有' if task['img_url'] else '无'}")
            console.print(f"  旁白: {task['audio_text'][:50]}...")

        console.print(f"\n[dim]开始生成 {len(video_tasks)} 个视频片段...[/dim]")
        console.print(f"[dim]这可能需要几分钟，请耐心等待...[/dim]\n")

        # 批量生成视频
        video_results = await video_client.generate_from_shots(
            video_tasks,
            use_cache=True,
        )

        # 统计结果（VideoGenerationResult对象使用.is_successful()方法）
        successful_videos = [r for r in video_results if r.is_successful()]
        console.print(f"\n[green]✓ 视频生成完成: {len(successful_videos)}/{len(video_results)} 成功[/green]")

        # 显示视频URL
        console.print(f"\n[bold]生成的视频URL:[/bold]")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("序号", style="dim", width=6)
        table.add_column("状态", width=8)
        table.add_column("任务ID", width=20)
        table.add_column("视频URL", width=50)

        for i, result in enumerate(video_results):
            if result.is_successful():
                table.add_row(
                    f"{i+1}",
                    "[green]✓[/green]",
                    result.task_id[:16] + "...",
                    result.video_url[:60] + "..." if result.video_url and len(result.video_url) > 60 else result.video_url
                )
            else:
                table.add_row(
                    f"{i+1}",
                    "[red]✗[/red]",
                    "N/A",
                    result.error[:40] + "..." if result.error else "未知错误"
                )

        console.print(table)

        # ==================== 保存结果 ====================
        console.print(f"\n{Rule(style='dim')}")
        console.print(f"\n[bold yellow]💾 保存结果[/bold yellow]\n")

        output_dir = Path("./outputs/image_video_test")
        output_dir.mkdir(parents=True, exist_ok=True)

        # 保存完整结果
        result_file = output_dir / "generation_results.json"
        results = {
            "storyboard_file": storyboard_file,
            "image_generation": {
                "total": len(image_tasks),
                "successful": successful_count,
                "results": [
                    {
                        "index": i,
                        "image_url": url if url else None,
                    }
                    for i, url in enumerate(image_urls)
                ]
            },
            "video_generation": {
                "total": len(video_tasks),
                "successful": len(successful_videos),
                "results": [
                    {
                        "index": i,
                        "task_id": r.task_id,
                        "video_url": r.video_url,
                        "error": r.error,
                    }
                    for i, r in enumerate(video_results)
                ]
            },
        }

        with open(result_file, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        console.print(f"[green]✓ 结果已保存到: {result_file}[/green]")

        # ==================== 总结 ====================
        console.print(f"\n{Rule(style='bold cyan')}")
        console.print(f"\n[bold cyan]📊 生成总结[/bold cyan]\n")

        console.print(f"  图片生成: {successful_count}/{len(image_tasks)} 成功")
        console.print(f"  视频生成: {len(successful_videos)}/{len(video_tasks)} 成功")
        console.print(f"  总耗时: 约5-10分钟")

        if successful_videos:
            console.print(f"\n[green bold]✓ 测试完成！可以继续下载和组装视频[/green bold]")
        else:
            console.print(f"\n[yellow]⚠️  视频生成失败，请检查API配置和网络连接[/yellow]")

    except Exception as e:
        console.print(f"\n[red]✗ 生成失败: {e}[/red]")
        import traceback
        console.print(traceback.format_exc())


if __name__ == "__main__":
    asyncio.run(main())
