"""测试文案生成器的输出."""

import json
import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from src.core.analyzer import DemandAnalyzer
from src.core.script_writer import ScriptWriter
from src.config import get_settings

# 设置日志
console = Console()
logging.basicConfig(
    level="INFO",
    format="%(message)s",
    handlers=[RichHandler(console=console, rich_tracebacks=True)],
)

logger = logging.getLogger(__name__)


def display_script_result(script):
    """美化显示文案结果."""
    console.print(f"\n[bold cyan]📝 文案生成结果[/bold cyan]")
    console.print(f"[dim]标题: {script.title}[/dim]\n")

    # 基本统计
    console.print("[bold yellow]📊 基本统计[/bold yellow]")
    console.print(f"  总时长: {script.total_duration}秒")
    console.print(f"  总字数: {script.word_count}字")
    console.print(f"  段落数: {len(script.sections)}个")
    console.print(f"  语速: {script.word_count / script.total_duration:.1f}字/秒\n")

    # 段落详情
    console.print("[bold yellow]📋 段落详情 (6段式结构)[/bold yellow]")
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("序号", style="dim", width=6)
    table.add_column("类型", style="cyan", width=12)
    table.add_column("时长", style="yellow", width=8)
    table.add_column("字幕样式", style="green", width=10)
    table.add_column("文案内容", width=50)
    table.add_column("画面提示", style="dim", width=30)

    section_type_names = {
        "hook": "黄金开场",
        "pain_point": "痛点阐述",
        "concept": "核心知识",
        "example": "实例演示",
        "summary": "总结升华",
        "cta": "引导互动",
    }

    for i, section in enumerate(script.sections, 1):
        content_preview = section.content[:40] + "..." if len(section.content) > 40 else section.content
        visual_preview = section.visual_cue[:25] + "..." if len(section.visual_cue) > 25 else section.visual_cue

        table.add_row(
            f"{i}",
            section_type_names.get(section.type.value, section.type.value),
            f"{section.duration}s",
            section.subtitle_style,
            content_preview,
            visual_preview,
        )

    console.print(table)

    # 完整文案
    console.print(f"\n[bold yellow]📄 完整文案[/bold yellow]")
    console.print(Panel(script.full_text, border_style="blue", padding=(1, 2)))

    # 抖音元数据
    if script.douyin_metadata:
        console.print(f"\n[bold yellow]📱 抖音元数据[/bold yellow]")
        console.print(f"  建议标题: {script.douyin_metadata.suggested_title}")
        console.print(f"  视频描述: {script.douyin_metadata.description}")
        console.print(f"  话题标签: {' '.join(script.douyin_metadata.hashtags)}")

        cover_lines = script.douyin_metadata.cover_text.split('\\n')
        console.print(f"  封面文字:")
        for line in cover_lines:
            console.print(f"    {line}")


def main():
    """主函数."""
    # 测试案例
    test_cases = [
        {
            "concept": "认知失调",
            "audience": "大学生",
            "duration": 60,
            "style": "douyin_viral"
        },
    ]

    settings = get_settings()
    console.print(Panel.fit(
        f"[bold]ViDraft 文案生成器测试[/bold]\n\n"
        f"缓存: {'启用' if settings.cache.enabled else '禁用'}\n"
        f"缓存目录: {settings.cache.scripts_dir}\n"
        f"LLM模型: {settings.bailian.llm_model}\n"
        f"脚本结构: {settings.douyin.script_structure}",
        title="配置",
        border_style="blue",
    ))

    for test_case in test_cases:
        concept = test_case["concept"]
        audience = test_case["audience"]
        duration = test_case["duration"]
        style = test_case["style"]

        console.print(f"\n{'='*60}")
        console.print(f"[bold blue]测试案例:[/bold blue] {concept}")
        console.print(f"[dim]受众:[/dim] {audience} | [dim]时长:[/dim] {duration}秒 | [dim]风格:[/dim] {style}")
        console.print(f"{'='*60}\n")

        try:
            # 第一步：需求分析
            console.print("[bold blue]🔍 第1步: 需求分析...[/bold blue]")
            analyzer = DemandAnalyzer(cache_enabled=True)
            analysis = analyzer.analyze(
                concept=concept,
                target_audience=audience,
                duration=duration,
                use_cache=True,
            )
            console.print(f"  ✓ 分析完成 - 识别了 {len(analysis.get('concepts', []))} 个核心概念\n")

            # 第二步：文案生成
            console.print("[bold blue]✍️  第2步: 文案生成...[/bold blue]")
            writer = ScriptWriter(cache_enabled=True)
            script = writer.generate(
                analysis=analysis,
                duration=duration,
                target_audience=audience,
                style=style,
                use_cache=True,
            )
            console.print(f"  ✓ 文案生成完成\n")

            # 显示结果
            display_script_result(script)

            # 保存结果
            output_dir = Path("./outputs/scripts")
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"{concept}_{audience}_{duration}s.json"

            result = {
                "concept": concept,
                "analysis": analysis,
                "script": {
                    "script_id": script.script_id if hasattr(script, 'script_id') else "unknown",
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
                },
            }

            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            console.print(f"\n[green]✓ 结果已保存到: {output_file}[/green]")

        except Exception as e:
            console.print(f"\n[red]✗ 生成失败: {e}[/red]")
            import traceback
            console.print(traceback.format_exc())


if __name__ == "__main__":
    main()
