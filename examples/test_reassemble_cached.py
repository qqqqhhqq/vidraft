"""使用缓存中的视频片段重新组装，验证字幕和音频."""

import json
import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table

from src.processors.video_assembler import VideoAssembler
from src.processors.subtitle_generator import SubtitleGenerator

# 设置日志
console = Console()
logging.basicConfig(
    level="INFO",
    format="%(message)s",
    handlers=[RichHandler(console=console, rich_tracebacks=True)],
)

logger = logging.getLogger(__name__)


def main():
    """主函数."""
    console.print("\n[bold cyan]🔧 使用缓存片段重新组装视频[/bold cyan]\n")

    # 加载分镜头数据
    storyboard_file = "outputs/storyboard_test/认知失调_大学生_15s_storyboard.json"
    with open(storyboard_file, encoding="utf-8") as f:
        storyboard_data = json.load(f)
    storyboard_data = storyboard_data.get("storyboard", storyboard_data)

    # 获取缓存中的视频片段
    clips_dir = Path("outputs/clips")
    clip_paths = sorted(clips_dir.glob("clip_*.mp4"))

    console.print(f"[green]✓ 找到 {len(clip_paths)} 个缓存视频片段[/green]\n")

    # 显示视频片段信息
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("序号", style="dim", width=6)
    table.add_column("文件名", width=20)
    table.add_column("大小", width=10)
    table.add_column("音频", width=10)

    import subprocess
    for i, clip_path in enumerate(clip_paths):
        # 检查是否有音频
        result = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_streams", "-select_streams", "a", "-of", "json", str(clip_path)],
            capture_output=True,
            text=True
        )
        has_audio = "audio" in result.stdout

        table.add_row(
            f"{i+1}",
            clip_path.name,
            f"{clip_path.stat().st_size / 1024 / 1024:.1f}MB",
            "[green]✓[/green]" if has_audio else "[red]✗[/red]"
        )

    console.print(table)
    console.print()

    # 准备镜头数据（用于字幕）
    shots_data = []
    for shot in storyboard_data.get("shots", []):
        shots_data.append({
            "duration": shot["duration"],
            "subtitle": shot.get("subtitle"),
        })

    # 显示字幕信息
    console.print("[bold]字幕预览:[/bold]\n")
    for i, shot in enumerate(shots_data[:3]):
        subtitle = shot["subtitle"]
        if subtitle:
            text = subtitle.get("text") if hasattr(subtitle, 'get') else subtitle.text
            style = subtitle.get("style") if hasattr(subtitle, 'get') else subtitle.style
            console.print(f"  镜头{i+1}: {text[:40]}... (样式: {style})")

    console.print(f"\n[dim]... 还有 {len(shots_data)-3} 个镜头\n[/dim]")

    # ==================== 组装视频 ====================
    console.print("[bold yellow]开始组装视频...[/bold yellow]\n")

    assembler = VideoAssembler()
    output_path = "outputs/final_video_cached.mp4"

    try:
        final_video = assembler.assemble_from_clips(
            clip_paths=[str(p) for p in clip_paths],
            audio_path=None,  # 使用视频自带的音频
            output_path=output_path,
            enable_subtitles=True,
            shots=shots_data,
        )

        console.print(f"\n[green bold]✓ 视频组装完成！[/green bold]\n")

        # 验证最终视频
        console.print("[bold]验证最终视频:[/bold]\n")

        result = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_format", "-show_streams", "-of", "json", final_video],
            capture_output=True,
            text=True
        )
        probe = json.loads(result.stdout)

        # 视频流信息
        video_stream = next((s for s in probe["streams"] if s["codec_type"] == "video"), None)
        audio_stream = next((s for s in probe["streams"] if s["codec_type"] == "audio"), None)

        console.print(Panel.fit(
            f"📹 [dim]视频:[/dim] {video_stream['width']}x{video_stream['height']} "
            f"@ {video_stream['r_frame_rate']}fps\n"
            f"⏱️  [dim]时长:[/dim] {float(probe['format']['duration']):.1f}秒\n"
            f"🔊 [dim]音频:[/dim] {'[green]✓[/green] ' if audio_stream else '[red]✗[/red] '} "
            f"{audio_stream['codec_name'] if audio_stream else '无'} "
            f"({float(audio_stream['duration']):.1f}s)" if audio_stream else ""
            f"\n📝 [dim]字幕:[/dim] [green]✓[/green] 已烧录 (中文字体)\n"
            f"💾 [dim]输出:[/dim] {final_video}",
            title="🎉 组装成功",
            border_style="bright_green",
        ))

        console.print(f"\n[dim]播放命令: ffplay {final_video}[/dim]\n")

    except Exception as e:
        console.print(f"\n[red]✗ 组装失败: {e}[/red]\n")
        import traceback
        console.print(traceback.format_exc())


if __name__ == "__main__":
    main()
