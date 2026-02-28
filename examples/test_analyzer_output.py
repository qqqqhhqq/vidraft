"""测试需求分析器的输出."""

import json
import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from src.core.analyzer import DemandAnalyzer
from src.config import get_settings

# 设置日志
console = Console()
logging.basicConfig(
    level="INFO",
    format="%(message)s",
    handlers=[RichHandler(console=console, rich_tracebacks=True)],
)

logger = logging.getLogger(__name__)


def display_analysis_result(analysis: dict, concept: str):
    """美化显示分析结果."""
    console.print(f"\n[bold cyan]📊 需求分析结果[/bold cyan]")
    console.print(f"[dim]概念: {concept}[/dim]\n")

    # 1. 核心概念
    console.print("[bold yellow]1️⃣ 核心概念拆解[/bold yellow]")
    for i, concept_data in enumerate(analysis.get("concepts", []), 1):
        console.print(f"\n  [bold]概念 {i}:[/bold] {concept_data.get('name')}")
        console.print(f"  [dim]定义:[/dim] {concept_data.get('definition')}")
        console.print(f"  [dim]关键点:[/dim]")
        for point in concept_data.get("key_points", []):
            console.print(f"    • {point}")
        console.print(f"  [dim]难度:[/dim] {concept_data.get('difficulty_level')}")
        if "douyin_angle" in concept_data:
            console.print(f"  [dim]抖音角度:[/dim] {concept_data.get('douyin_angle')}")

    # 2. 叙事结构
    console.print(f"\n[bold yellow]2️⃣ 叙事结构[/bold yellow]")
    narrative = analysis.get("narrative_structure", {})
    console.print(f"  类型: {narrative.get('type')}")
    console.print(f"  开场策略: {narrative.get('hook_strategy')}")
    console.print(f"  段落: {', '.join(narrative.get('sections', []))}")

    # 3. 视觉风格
    console.print(f"\n[bold yellow]3️⃣ 视觉风格[/bold yellow]")
    visual = analysis.get("visual_style", {})
    console.print(f"  类型: {visual.get('type')}")
    console.print(f"  色彩方案: {visual.get('color_scheme')}")
    console.print(f"  动画风格: {visual.get('animation_style')}")
    console.print(f"  镜头节奏: {visual.get('shot_pacing')}")

    # 4. 时长分配
    console.print(f"\n[bold yellow]4️⃣ 时长分配 (6段式结构)[/bold yellow]")
    duration = analysis.get("duration_allocation", {})
    table = Table(show_header=False, box=None)
    table.add_column("阶段", style="cyan")
    table.add_column("时长", style="yellow")
    table.add_row("黄金开场", f"{duration.get('hook', 0)}秒")
    table.add_row("痛点阐述", f"{duration.get('pain_point', 0)}秒")
    table.add_row("核心知识", f"{duration.get('concept', 0)}秒")
    table.add_row("实例演示", f"{duration.get('example', 0)}秒")
    table.add_row("总结升华", f"{duration.get('summary', 0)}秒")
    table.add_row("引导互动", f"{duration.get('cta', 0)}秒")
    console.print(table)

    # 5. 抖音优化
    console.print(f"\n[bold yellow]5️⃣ 抖音优化建议[/bold yellow]")
    douyin = analysis.get("douyin_optimization", {})
    console.print(f"  开场策略: {douyin.get('hook_strategy')}")
    console.print(f"  开场示例:")
    for example in douyin.get("hook_examples", []):
        console.print(f"    • {example}")
    console.print(f"  话题标签: {' '.join(douyin.get('hashtag_suggestions', []))}")

    # 6. 其他信息
    console.print(f"\n[bold yellow]6️⃣ 其他信息[/bold yellow]")
    console.print(f"  预估时长: {analysis.get('estimated_duration', 0)}秒")
    console.print(f"  复杂度: {analysis.get('complexity_level', 'unknown')}")


def main():
    """主函数."""
    # 测试概念
    test_cases = [
        {"concept": "认知失调", "audience": "大学生", "duration": 60},
        # {"concept": "机会成本", "audience": "职场新人", "duration": 30},
        # {"concept": "破窗效应", "audience": "高中生", "duration": 45},
    ]

    settings = get_settings()
    console.print(Panel.fit(
        f"[bold]ViDraft 需求分析器测试[/bold]\n\n"
        f"缓存: {'启用' if settings.cache.enabled else '禁用'}\n"
        f"缓存目录: {settings.cache.analysis_dir}\n"
        f"LLM模型: {settings.bailian.llm_model}",
        title="配置",
        border_style="blue",
    ))

    for test_case in test_cases:
        concept = test_case["concept"]
        audience = test_case["audience"]
        duration = test_case["duration"]

        console.print(f"\n{'='*60}")
        console.print(f"[bold blue]测试案例:[/bold blue] {concept}")
        console.print(f"[dim]受众:[/dim] {audience} | [dim]时长:[/dim] {duration}秒")
        console.print(f"{'='*60}\n")

        try:
            # 创建分析器
            analyzer = DemandAnalyzer(cache_enabled=True)

            # 执行分析
            console.print("[bold blue]🔍 开始分析...[/bold blue]\n")
            result = analyzer.analyze(
                concept=concept,
                target_audience=audience,
                duration=duration,
                use_cache=True,
            )

            # 显示结果
            display_analysis_result(result, concept)

            # 保存结果
            output_dir = Path("./outputs/analysis")
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"{concept}_{audience}_{duration}s.json"

            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            console.print(f"\n[green]✓ 结果已保存到: {output_file}[/green]")

        except Exception as e:
            console.print(f"\n[red]✗ 分析失败: {e}[/red]")
            import traceback
            console.print(traceback.format_exc())


if __name__ == "__main__":
    main()
