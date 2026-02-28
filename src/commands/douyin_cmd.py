"""Douyin-specific CLI commands."""

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.utils import CoverGenerator, HashtagGenerator, TitleOptimizer

console = Console()


@click.group()
def douyin():
    """抖音专项功能命令."""
    pass


@douyin.command("tags")
@click.argument("concept")
@click.option("--title", "-t", help="视频标题")
@click.option("--content", "-c", help="内容摘要")
@click.option("--category", "-cat", default="教育", help="内容分类")
@click.option("--count", "-n", default=5, help="生成数量")
@click.option("--trending", is_flag=True, help="显示热门标签")
def generate_tags(
    concept: str,
    title: str | None,
    content: str | None,
    category: str,
    count: int,
    trending: bool,
):
    """生成抖音话题标签.

    \b
    示例:
        vidraft douyin tags "认知失调理论"
        vidraft douyin tags "认知失调" --title "为什么你死活不肯认错" --count 8
        vidraft douyin tags "心理学" --trending
    """
    if trending:
        generator = HashtagGenerator()
        tags = generator.get_trending_tags(category, limit=count)

        console.print(f"\n[bold cyan]📈 {category}类热门话题标签[/bold cyan]\n")

        table = Table(show_header=False, show_edge=False)
        table.add_column("标签", style="cyan")
        table.add_column("热度", style="yellow")

        for i, tag in enumerate(tags, 1):
            # 模拟热度数据
            heat = f"{100 - i * 5}万+"
            table.add_row(f"{i}. {tag}", heat)

        console.print(table)
        return

    # 生成自定义标签
    if not title:
        title = f"关于{concept}的科普视频"

    if not content:
        content = f"本视频讲解{concept}的核心概念和应用"

    generator = HashtagGenerator()
    tags = generator.generate(title, content, category, count)

    console.print(f"\n[bold cyan]🏷️  生成的话题标签[/bold cyan]\n")
    console.print(f"[dim]视频标题:[/dim] {title}")
    console.print(f"[dim]内容分类:[/dim] {category}\n")

    # 显示标签
    tag_text = "  ".join(tags)
    console.print(f"[bold white]{tag_text}[/bold white]\n")

    # 复制友好格式
    console.print("[dim]复制格式:[/dim]")
    console.print(f"".join(tags))


@douyin.command("cover")
@click.argument("concept")
@click.option("--title", "-t", help="视频标题")
@click.option("--hook", "-h", help="黄金3秒钩子")
@click.option("--style", "-s", default="douyin_viral", help="封面风格")
def generate_cover(concept: str, title: str | None, hook: str | None, style: str):
    """生成抖音封面文字.

    \b
    示例:
        vidraft douyin cover "认知失调理论"
        vidraft douyin cover "认知失调" --title "为什么你死活不肯认错" --hook "你有没有发现，有些人明明错了，却死活不肯承认？"
    """
    if not title:
        title = f"关于{concept}的深度解析"

    if not hook:
        hook = f"你真的了解{concept}吗？"

    generator = CoverGenerator()
    cover_text = generator.generate(concept, title, hook, style)

    console.print(f"\n[bold cyan]🎨 封面文字设计[/bold cyan]\n")
    console.print(f"[dim]视频概念:[/dim] {concept}")
    console.print(f"[dim]设计风格:[/dim] {style}\n")

    # 主标题
    console.print(Panel.fit(
        f"[bold white on red] {cover_text.main_title} [/bold white on red]",
        title="主标题",
        border_style="bright_red",
    ))

    # 副标题
    console.print(f"\n[bold yellow]副标题:[/bold yellow] {cover_text.subtitle}")

    # 强调文字
    if cover_text.accent_text:
        console.print(f"[bold red]强调:[/bold red] {cover_text.accent_text}")

    # CTA
    if cover_text.cta_text:
        console.print(f"[dim]CTA:[/dim] {cover_text.cta_text}")

    # 生成设计稿数据
    design_data = generator.format_for_design(cover_text)
    console.print(f"\n[bold cyan]📐 设计稿数据[/bold cyan]")
    console.print(f"[dim]主标题位置: ({design_data['main_title']['position']['x']}, {design_data['main_title']['position']['y']})[/dim]")
    console.print(f"[dim]主标题字号: {design_data['main_title']['font_size']}px[/dim]")
    console.print(f"[dim]副标题位置: ({design_data['subtitle']['position']['x']}, {design_data['subtitle']['position']['y']})[/dim]")
    console.print(f"[dim]副标题字号: {design_data['subtitle']['font_size']}px[/dim]")


@douyin.command("title")
@click.argument("title")
@click.option("--concept", "-c", help="核心概念")
@click.option("--audience", "-a", default="大学生", help="目标受众")
@click.option("--count", "-n", default=5, help="生成建议数量")
def optimize_title(title: str, concept: str | None, audience: str, count: int):
    """优化抖音视频标题.

    \b
    示例:
        vidraft douyin title "认知失调理论解析"
        vidraft douyin title "认知失调" --concept "认知失调理论" --count 8 --audience "大学生"
    """
    if not concept:
        concept = title[:10]

    generator = TitleOptimizer()

    # 先分析原标题
    console.print(f"\n[bold cyan]📊 原标题分析[/bold cyan]\n")
    console.print(f"[dim]标题:[/dim] {title}")
    console.print(f"[dim]字数:[/dim] {len(title)}字\n")

    analysis = generator.analyze_title(title)

    # 显示得分
    score_color = "green" if analysis["score"] >= 70 else "yellow" if analysis["score"] >= 50 else "red"
    console.print(f"[bold {score_color}]得分: {analysis['score']:.0f}/{analysis['max_score']}[/bold {score_color}]")

    # 显示反馈
    console.print(f"\n[bold]分析反馈:[/bold]")
    for feedback in analysis["feedback"]:
        console.print(f"  {feedback}")

    # 显示改进建议
    if analysis["suggestions"]:
        console.print(f"\n[bold yellow]改进建议:[/bold yellow]")
        for suggestion in analysis["suggestions"]:
            console.print(f"  • {suggestion}")

    # 生成优化建议
    console.print(f"\n[bold cyan]💡 优化建议[/bold cyan]\n")
    suggestions = generator.optimize(title, concept, audience, count)

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("类型", width=12)
    table.add_column("标题", width=35)
    table.add_column("得分", justify="right", width=8)
    table.add_column("推荐理由")

    for s in suggestions:
        score_color = "green" if s.score >= 80 else "yellow" if s.score >= 70 else "red"
        table.add_row(
            s.category,
            s.title,
            f"[{score_color}]{s.score:.0f}[/{score_color}]",
            s.reason,
        )

    console.print(table)


@douyin.command("trending")
@click.option("--category", "-c", default="教育", help="内容分类")
@click.option("--limit", "-n", default=10, help="显示数量")
def show_trending(category: str, limit: int):
    """查看抖音热门话题标签.

    \b
    示例:
        vidraft douyin trending
        vidraft douyin trending --category 心理 --limit 15
    """
    generator = HashtagGenerator()
    tags = generator.get_trending_tags(category, limit=limit)

    console.print(f"\n[bold cyan]🔥 {category}类热门话题标签[/bold cyan]\n")

    for i, tag in enumerate(tags, 1):
        # 模拟热度指数
        heat_index = 95 - (i - 1) * 5
        emoji = "🔥" if i <= 3 else "📈" if i <= 6 else "📊"

        console.print(
            f"{emoji}  [cyan]{i}. {tag}[/cyan]  "
            f"[dim](热度: {heat_index}万+)[/dim]"
        )

    console.print(f"\n[dim]提示: 将这些标签添加到视频中可以提高曝光率[/dim]\n")


__all__ = ["douyin"]
