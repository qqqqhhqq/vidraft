"""测试完整工作流的输出 - 需求分析 → 文案生成 → 分镜头设计."""

import json
import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule

from src.core.analyzer import DemandAnalyzer
from src.core.script_writer import ScriptWriter
from src.core.storyboard import StoryboardDesigner
from src.config import get_settings

# 设置日志
console = Console()
logging.basicConfig(
    level="INFO",
    format="%(message)s",
    handlers=[RichHandler(console=console, rich_tracebacks=True)],
)

logger = logging.getLogger(__name__)


def display_section_title(title: str, step: int, total: int):
    """显示阶段标题."""
    console.print(f"\n{'='*60}")
    console.print(f"[bold cyan]第{step}/{total}阶段: {title}[/bold cyan]")
    console.print(f"{'='*60}\n")


def display_analysis_result(analysis: dict, concept: str):
    """显示需求分析结果."""
    console.print("[bold yellow]📊 需求分析结果[/bold yellow]\n")

    # 1. 核心概念
    console.print("[bold]1️⃣ 核心概念拆解[/bold]")
    for i, concept_data in enumerate(analysis.get("concepts", []), 1):
        console.print(f"\n  [cyan]概念 {i}:[/cyan] {concept_data.get('name')}")
        console.print(f"  [dim]定义:[/dim] {concept_data.get('definition')}")
        console.print(f"  [dim]关键点:[/dim]")
        for point in concept_data.get("key_points", []):
            console.print(f"    • {point}")
        console.print(f"  [dim]难度:[/dim] {concept_data.get('difficulty_level')}")

    # 2. 叙事结构
    console.print(f"\n[bold]2️⃣ 叙事结构[/bold]")
    narrative = analysis.get("narrative_structure", {})
    console.print(f"  类型: {narrative.get('type')}")
    console.print(f"  开场策略: {narrative.get('hook_strategy')}")

    # 3. 视觉风格
    console.print(f"\n[bold]3️⃣ 视觉风格[/bold]")
    visual = analysis.get("visual_style", {})
    console.print(f"  类型: {visual.get('type')}")
    console.print(f"  色彩: {visual.get('color_scheme')}")
    console.print(f"  动画: {visual.get('animation_style')}")

    # 4. 时长分配
    console.print(f"\n[bold]4️⃣ 时长分配[/bold]")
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
    console.print(f"\n[bold]5️⃣ 抖音优化建议[/bold]")
    douyin = analysis.get("douyin_optimization", {})
    console.print(f"  开场示例:")
    for example in douyin.get("hook_examples", [])[:2]:
        console.print(f"    • {example}")
    console.print(f"  话题标签: {' '.join(douyin.get('hashtag_suggestions', []))}")


def display_script_result(script):
    """显示文案生成结果."""
    console.print(f"\n[bold yellow]📝 文案生成结果[/bold yellow]")
    console.print(f"[dim]标题: {script.title}[/dim]\n")

    # 基本统计
    console.print("[bold]📊 基本统计[/bold]")
    console.print(f"  总时长: {script.total_duration}秒")
    console.print(f"  总字数: {script.word_count}字")
    console.print(f"  段落数: {len(script.sections)}个")
    console.print(f"  语速: {script.word_count / script.total_duration:.1f}字/秒\n")

    # 段落详情
    console.print("[bold]📋 段落详情[/bold]")
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("序号", style="dim", width=6)
    table.add_column("类型", style="cyan", width=12)
    table.add_column("时长", style="yellow", width=8)
    table.add_column("文案内容", width=50)

    section_type_names = {
        "hook": "黄金开场",
        "pain_point": "痛点阐述",
        "concept": "核心知识",
        "example": "实例演示",
        "summary": "总结升华",
        "cta": "引导互动",
    }

    for i, section in enumerate(script.sections, 1):
        content_preview = section.content[:45] + "..." if len(section.content) > 45 else section.content
        table.add_row(
            f"{i}",
            section_type_names.get(section.type.value, section.type.value),
            f"{section.duration}s",
            content_preview,
        )

    console.print(table)

    # 完整文案
    console.print(f"\n[bold]📄 完整文案[/bold]")
    console.print(Panel(script.full_text, border_style="blue", padding=(1, 2)))

    # 抖音元数据
    if script.douyin_metadata:
        console.print(f"\n[bold]📱 抖音元数据[/bold]")
        console.print(f"  建议标题: {script.douyin_metadata.suggested_title}")
        console.print(f"  话题标签: {' '.join(script.douyin_metadata.hashtags)}")


def display_storyboard_result(storyboard):
    """显示分镜头设计结果."""
    console.print(f"\n[bold yellow]🎬 分镜头设计结果[/bold yellow]")
    console.print(f"[dim]分镜头ID: {storyboard.storyboard_id}[/dim]\n")

    # 统计信息
    console.print("[bold]📊 统计信息[/bold]")
    console.print(f"  总镜头数: {storyboard.total_shots}个")
    console.print(f"  总时长: {storyboard.total_duration:.1f}秒")
    console.print(f"  平均时长: {storyboard.total_duration / storyboard.total_shots:.1f}秒/镜头")
    console.print(f"  画面比例: {storyboard.aspect_ratio}")

    # 镜头类型统计
    shot_type_count = {}
    for shot in storyboard.shots:
        shot_type = shot.shot_type.value
        shot_type_count[shot_type] = shot_type_count.get(shot_type, 0) + 1

    console.print(f"\n[bold]📹 镜头类型分布[/bold]")
    for shot_type, count in shot_type_count.items():
        console.print(f"  {shot_type}: {count}个")

    # 镜头列表
    console.print(f"\n[bold]🎞️ 镜头列表 (前10个)[/bold]")
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("序号", style="dim", width=6)
    table.add_column("时长", style="yellow", width=8)
    table.add_column("类型", style="cyan", width=12)
    table.add_column("画面描述", width=50)
    table.add_column("转场", style="green", width=8)

    for shot in storyboard.shots[:10]:
        visual_preview = shot.visual_prompt[:35] + "..." if len(shot.visual_prompt) > 35 else shot.visual_prompt
        table.add_row(
            f"{shot.sequence}",
            f"{shot.duration:.1f}s",
            shot.shot_type.value,
            visual_preview,
            shot.transition.type.value,
        )

    if len(storyboard.shots) > 10:
        console.print(table)
        console.print(f"[dim]... 还有 {len(storyboard.shots) - 10} 个镜头[/dim]")
    else:
        console.print(table)


def main():
    """主函数 - 完整工作流测试."""
    # 测试概念
    test_cases = [
        {
            "concept": "认知失调",
            "audience": "大学生",
            "duration": 60,
            "style": "douyin_viral",
            "aspect_ratio": "9:16"
        },
    ]

    settings = get_settings()
    console.print(Panel.fit(
        f"[bold]ViDraft 完整工作流测试[/bold]\n\n"
        f"测试流程: 需求分析 → 文案生成 → 分镜头设计\n\n"
        f"缓存: {'启用' if settings.cache.enabled else '禁用'}\n"
        f"LLM模型: {settings.bailian.llm_model}",
        title="配置",
        border_style="blue",
    ))

    for test_case in test_cases:
        concept = test_case["concept"]
        audience = test_case["audience"]
        duration = test_case["duration"]
        style = test_case["style"]
        aspect_ratio = test_case["aspect_ratio"]

        console.print(f"\n[bold blue]测试案例:[/bold blue] {concept}")
        console.print(f"[dim]受众: {audience} | 时长: {duration}秒 | 风格: {style} | 比例: {aspect_ratio}[/dim]")

        try:
            # ==================== 阶段1: 需求分析 ====================
            display_section_title("需求分析", 1, 3)

            analyzer = DemandAnalyzer(cache_enabled=True)
            analysis = analyzer.analyze(
                concept=concept,
                target_audience=audience,
                duration=duration,
                use_cache=True,
            )

            console.print("[green]✓ 需求分析完成[/green]\n")
            display_analysis_result(analysis, concept)

            # ==================== 阶段2: 文案生成 ====================
            console.print(Rule(style="dim"))
            display_section_title("文案生成", 2, 3)

            writer = ScriptWriter(cache_enabled=True)
            script = writer.generate(
                analysis=analysis,
                duration=duration,
                target_audience=audience,
                style=style,
                use_cache=True,
            )

            console.print("[green]✓ 文案生成完成[/green]\n")
            display_script_result(script)

            # ==================== 阶段3: 分镜头设计 ====================
            console.print(Rule(style="dim"))
            display_section_title("分镜头设计", 3, 3)

            designer = StoryboardDesigner(cache_enabled=True)
            storyboard = designer.design(
                script=script,
                aspect_ratio=aspect_ratio,
                use_cache=True,
            )

            console.print("[green]✓ 分镜头设计完成[/green]\n")
            display_storyboard_result(storyboard)

            # ==================== 保存结果 ====================
            console.print(Rule(style="dim"))
            console.print(f"\n[bold green]💾 保存结果[/bold green]\n")

            output_dir = Path("./outputs/full_workflow")
            output_dir.mkdir(parents=True, exist_ok=True)

            # 保存完整工作流结果
            output_file = output_dir / f"{concept}_{audience}_{duration}s_full.json"

            result = {
                "concept": concept,
                "test_case": test_case,
                "phase1_analysis": analysis,
                "phase2_script": {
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
                "phase3_storyboard": {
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
                            "subtitle": s.subtitle if hasattr(s, 'subtitle') else None,
                        }
                        for s in storyboard.shots
                    ],
                    "total_duration": storyboard.total_duration,
                    "metadata": storyboard.metadata,
                },
            }

            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            console.print(f"[green]✓ 完整结果已保存到: {output_file}[/green]")

            # 显示最终统计
            console.print(f"\n{Rule(style='bold cyan')}")
            console.print(f"\n[bold cyan]📈 工作流完成统计[/bold cyan]\n")
            console.print(f"  需求分析: 识别了 {len(analysis.get('concepts', []))} 个核心概念")
            console.print(f"  文案生成: {script.word_count}字, {len(script.sections)}个段落")
            console.print(f"  分镜头设计: {storyboard.total_shots}个镜头")
            console.print(f"  平均语速: {script.word_count / script.total_duration:.1f}字/秒")
            console.print(f"  平均镜头时长: {storyboard.total_duration / storyboard.total_shots:.1f}秒/镜头")

        except Exception as e:
            console.print(f"\n[red]✗ 工作流执行失败: {e}[/red]")
            import traceback
            console.print(traceback.format_exc())


if __name__ == "__main__":
    main()
