"""下载和组装视频片段."""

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
from src.generators.video_client import VideoGeneratorClient
from src.processors.video_assembler import VideoAssembler

# 设置日志
console = Console()
logging.basicConfig(
    level="INFO",
    format="%(message)s",
    handlers=[RichHandler(console=console, rich_tracebacks=True)],
)

logger = logging.getLogger(__name__)


async def main():
    """主函数."""
    # 结果文件
    result_file = "outputs/image_video_test/generation_results.json"

    console.print(f"\n[bold cyan]🎬 下载和组装视频[/bold cyan]\n")
    console.print(f"[dim]结果文件: {result_file}[/dim]\n")

    # 加载结果
    try:
        with open(result_file, encoding="utf-8") as f:
            results = json.load(f)

        video_results = results["video_generation"]["results"]
        successful_videos = [r for r in video_results if r["video_url"] is not None]

        console.print(f"[green]✓ 结果加载完成[/green]")
        console.print(f"  成功视频: {len(successful_videos)}/{len(video_results)}\n")
    except Exception as e:
        console.print(f"[red]✗ 加载结果失败: {e}[/red]")
        return

    # 加载分镜头数据（用于字幕信息）
    storyboard_file = results.get("storyboard_file", "outputs/storyboard_test/认知失调_大学生_15s_storyboard.json")
    try:
        with open(storyboard_file, encoding="utf-8") as f:
            storyboard_data = json.load(f)
        storyboard_data = storyboard_data.get("storyboard", storyboard_data)
        console.print(f"[green]✓ 分镜头数据加载完成[/green]\n")
    except Exception as e:
        console.print(f"[yellow]⚠️  加载分镜头失败: {e}[/yellow]\n")
        storyboard_data = {"shots": []}

    # ==================== 阶段1: 下载视频 ====================
    console.print(f"{Rule(style='bold cyan')}")
    console.print(f"[bold yellow]📥 阶段1: 下载视频片段[/bold yellow]\n")

    video_client = VideoGeneratorClient(cache_enabled=True)
    output_dir = Path("./outputs/clips")
    output_dir.mkdir(parents=True, exist_ok=True)

    clip_paths = []
    for i, result in enumerate(successful_videos):
        video_url = result["video_url"]
        task_id = result["task_id"]

        console.print(f"[dim]下载视频 {i+1}/{len(successful_videos)}: {task_id[:16]}...[/dim]")

        try:
            clip_path = output_dir / f"clip_{i:03d}.mp4"
            downloaded = await video_client.download_video(video_url, str(clip_path))
            clip_paths.append(downloaded)
            console.print(f"[green]✓[/green] 视频已下载: {clip_path}")
        except Exception as e:
            console.print(f"[red]✗[/red] 下载失败: {e}")

    console.print(f"\n[green]✓ 下载完成: {len(clip_paths)}/{len(successful_videos)}[/green]\n")

    if not clip_paths:
        console.print(f"[red]✗ 没有成功下载的视频，退出[/red]")
        return

    # ==================== 阶段2: 组装视频 ====================
    console.print(f"{Rule(style='bold cyan')}")
    console.print(f"[bold yellow]🎬 阶段2: 组装最终视频[/bold yellow]\n")

    assembler = VideoAssembler()

    # 准备镜头数据（用于字幕）
    shots_data = []
    for shot in storyboard_data.get("shots", []):
        shots_data.append({
            "duration": shot["duration"],
            "subtitle": shot.get("subtitle"),
        })

    # 输出路径
    output_path = Path("./outputs/final_video.mp4")

    console.print("[bold]组装参数:[/bold]")
    console.print(f"  视频片段: {len(clip_paths)} 个")
    console.print(f"  字幕: {'启用' if shots_data else '禁用'}")
    console.print(f"  输出路径: {output_path}\n")

    try:
        console.print("[dim]开始组装视频...[/dim]\n")
        final_video = assembler.assemble_from_clips(
            clip_paths=clip_paths,
            audio_path=None,  # Seedance内置音频
            output_path=str(output_path),
            enable_subtitles=len(shots_data) > 0,
            shots=shots_data,
        )

        console.print(f"\n{Rule(style='bold cyan')}")
        console.print(f"\n[green bold]✓ 视频组装完成！[/green bold]\n")

        # 获取视频信息
        video_info = assembler.get_video_info(final_video)
        width = video_info.get('video', {}).get('width', '?')
        height = video_info.get('video', {}).get('height', '?')
        fps = video_info.get('video', {}).get('fps', '?')
        duration = video_info.get('duration')
        duration_str = f"{duration:.1f}" if duration is not None else "?"

        console.print(Panel.fit(
            f"📹 [dim]规格:[/dim] {width}x{height} ({fps})fps\n"
            f"⏱️  [dim]时长:[/dim] {duration_str}秒\n"
            f"🎬 [dim]片段:[/dim] {len(clip_paths)}个\n"
            f"💾 [dim]输出:[/dim] {final_video}",
            title="🎉 完成",
            border_style="bright_green",
        ))

    except Exception as e:
        console.print(f"\n[red]✗ 组装失败: {e}[/red]")
        import traceback
        console.print(traceback.format_exc())


if __name__ == "__main__":
    asyncio.run(main())
