"""直接显示缓存的分镜头数据 - 不需要LLM调用."""

import json
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


def display_storyboard_from_file(file_path: Path):
    """从文件显示分镜头数据."""
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)

    console.print(Panel.fit(
        f"[bold]分镜头ID:[/bold] {data.get('storyboard_id')}\n"
        f"[bold]文案ID:[/bold] {data.get('script_id')}\n"
        f"[bold]镜头数:[/bold] {data.get('total_shots')}\n"
        f"[bold]总时长:[/bold] {data.get('total_duration')}秒\n"
        f"[bold]比例:[/bold] {data.get('aspect_ratio')}",
        title="📊 统计信息",
        border_style="cyan",
    ))

    # 镜头列表
    console.print(f"\n[bold yellow]🎞️ 镜头列表[/bold yellow]\n")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("序号", style="dim", width=6)
    table.add_column("时长", style="yellow", width=8)
    table.add_column("类型", style="cyan", width=12)
    table.add_column("转场", style="green", width=10)
    table.add_column("画面描述", width=50)
    table.add_column("字幕", style="dim", width=25)

    for shot in data.get("shots", []):
        # 截取过长的描述
        visual = shot.get("visual_prompt", "")
        if len(visual) > 45:
            visual = visual[:45] + "..."

        subtitle = shot.get("subtitle", {})
        subtitle_text = subtitle.get("text", "")[:22] if subtitle.get("text") else ""

        table.add_row(
            str(shot.get("sequence", "")),
            f"{shot.get('duration', 0)}s",
            shot.get("shot_type", ""),
            f"{shot.get('transition', {}).get('type', '')}({shot.get('transition', {}).get('duration', 0)}s)",
            visual,
            subtitle_text,
        )

    console.print(table)

    # 画面描述示例（完整版）
    console.print(f"\n[bold yellow]🎨 完整画面描述示例 (前3个镜头)[/bold yellow]\n")

    for i, shot in enumerate(data.get("shots", [])[:3], 1):
        console.print(f"[cyan]镜头{i}:[/cyan] {shot.get('shot_type')} ({shot.get('duration')}s)")
        console.print(f"  [dim]画面:[/dim] {shot.get('visual_prompt')}")
        console.print(f"  [dim]配音:[/dim] {shot.get('audio_text', '')}")
        console.print("")


def main():
    """主函数."""
    cache_dir = Path("/home/qiuhao/works/vidraft/cache/storyboards")

    console.print("[bold cyan]🎬 分镜头缓存查看器[/bold cyan]\n")

    # 列出所有缓存文件
    cache_files = sorted(cache_dir.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)

    if not cache_files:
        console.print("[yellow]没有找到缓存文件[/yellow]")
        return

    console.print(f"找到 {len(cache_files)} 个缓存文件\n")

    # 显示最近的3个文件
    for i, cache_file in enumerate(cache_files[:3], 1):
        console.print(f"\n{'='*70}")
        console.print(f"[bold]文件 {i}:[/bold] {cache_file.name}")
        console.print(f"[dim]修改时间: {cache_file.stat().st_mtime}[/dim]\n")

        display_storyboard_from_file(cache_file)


if __name__ == "__main__":
    main()
