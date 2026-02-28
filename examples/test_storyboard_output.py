"""测试分镜头设计器的输出."""

import json
import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule
from rich.tree import Tree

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


def display_storyboard_detailed(storyboard, script=None):
    """详细展示分镜头结果."""
    console.print(f"\n[bold cyan]🎬 分镜头设计详细结果[/bold cyan]")
    console.print(f"[dim]分镜头ID: {storyboard.storyboard_id}[/dim]")
    console.print(f"[dim]文案ID: {storyboard.script_id}[/dim]\n")

    # ==================== 统计信息 ====================
    console.print("[bold yellow]📊 统计信息[/bold yellow]\n")

    # 基本统计
    console.print("[bold]基本信息:[/bold]")
    console.print(f"  总镜头数: {storyboard.total_shots}个")
    console.print(f"  总时长: {storyboard.total_duration:.1f}秒")
    console.print(f"  平均时长: {storyboard.total_duration / storyboard.total_shots:.1f}秒/镜头")
    console.print(f"  画面比例: {storyboard.aspect_ratio}")

    # 镜头时长分布
    durations = [shot.duration for shot in storyboard.shots]
    console.print(f"\n[bold]时长分布:[/bold]")
    console.print(f"  最短: {min(durations):.1f}秒")
    console.print(f"  最长: {max(durations):.1f}秒")
    console.print(f"  平均: {sum(durations) / len(durations):.1f}秒")

    # 镜头类型统计
    shot_type_count = {}
    shot_type_duration = {}
    for shot in storyboard.shots:
        shot_type = shot.shot_type.value
        shot_type_count[shot_type] = shot_type_count.get(shot_type, 0) + 1
        shot_type_duration[shot_type] = shot_type_duration.get(shot_type, 0) + shot.duration

    console.print(f"\n[bold]镜头类型分布:[/bold]")
    type_table = Table(show_header=True, header_style="bold cyan")
    type_table.add_column("类型", style="cyan")
    type_table.add_column("数量", style="yellow")
    type_table.add_column("总时长", style="green")
    type_table.add_column("平均时长", style="magenta")

    for shot_type in sorted(shot_type_count.keys()):
        count = shot_type_count[shot_type]
        total_dur = shot_type_duration[shot_type]
        avg_dur = total_dur / count
        type_table.add_row(
            shot_type,
            f"{count}个",
            f"{total_dur:.1f}s",
            f"{avg_dur:.1f}s"
        )
    console.print(type_table)

    # 转场类型统计
    transition_count = {}
    for shot in storyboard.shots:
        trans_type = shot.transition.type.value
        transition_count[trans_type] = transition_count.get(trans_type, 0) + 1

    console.print(f"\n[bold]转场类型分布:[/bold]")
    for trans_type, count in transition_count.items():
        console.print(f"  {trans_type}: {count}次")

    # ==================== 镜头详情 ====================
    console.print(f"\n[bold yellow]🎞️ 镜头详情 (全部{len(storyboard.shots)}个)[/bold yellow]\n")

    # 创建详细的镜头表格
    detail_table = Table(show_header=True, header_style="bold magenta")
    detail_table.add_column("序号", style="dim", width=6)
    detail_table.add_column("ID", style="dim", width=12)
    detail_table.add_column("时长", style="yellow", width=8)
    detail_table.add_column("类型", style="cyan", width=12)
    detail_table.add_column("机位", style="blue", width=10)
    detail_table.add_column("转场", style="green", width=10)
    detail_table.add_column("画面描述", width=40)
    detail_table.add_column("配音文字", style="dim", width=30)

    for shot in storyboard.shots:
        visual_preview = shot.visual_prompt[:38] + "..." if len(shot.visual_prompt) > 38 else shot.visual_prompt
        audio_preview = shot.audio_text[:28] + "..." if len(shot.audio_text) > 28 else shot.audio_text

        detail_table.add_row(
            f"{shot.sequence}",
            shot.shot_id,
            f"{shot.duration:.1f}s",
            shot.shot_type.value,
            shot.camera,
            f"{shot.transition.type.value}({shot.transition.duration}s)",
            visual_preview,
            audio_preview,
        )

    console.print(detail_table)

    # ==================== 按段落分组 ====================
    if script and script.sections:
        console.print(f"\n[bold yellow]📋 按段落分组[/bold yellow]\n")

        section_shot_map = {}
        current_section_idx = 0
        accumulated_duration = 0.0

        for shot in storyboard.shots:
            accumulated_duration += shot.duration

            # 确定镜头属于哪个段落
            while current_section_idx < len(script.sections) - 1:
                if accumulated_duration <= sum(s.duration for s in script.sections[:current_section_idx + 1]):
                    break
                current_section_idx += 1

            section = script.sections[current_section_idx]
            if section.section_id not in section_shot_map:
                section_shot_map[section.section_id] = {
                    "section": section,
                    "shots": []
                }
            section_shot_map[section.section_id]["shots"].append(shot)

        # 显示每个段落的镜头
        for section_id, data in section_shot_map.items():
            section = data["section"]
            shots = data["shots"]

            console.print(f"[bold cyan]段落: {section.type.value}[/bold cyan] ({section.duration}s)")
            console.print(f"  [dim]文案: {section.content[:50]}...[/dim]")
            console.print(f"  镜头数: {len(shots)}个\n")

            for shot in shots:
                console.print(f"    [yellow]镜头{shot.sequence}[/yellow]: {shot.visual_prompt[:60]}...")

    # ==================== 风格标签 ====================
    console.print(f"\n[bold yellow]🏷️ 风格标签统计[/bold yellow]\n")

    all_tags = []
    for shot in storyboard.shots:
        all_tags.extend(shot.style_tags)

    tag_count = {}
    for tag in all_tags:
        tag_count[tag] = tag_count.get(tag, 0) + 1

    for tag, count in sorted(tag_count.items(), key=lambda x: x[1], reverse=True):
        console.print(f"  {tag}: {count}次")

    # ==================== 字幕信息 ====================
    console.print(f"\n[bold yellow]📝 字幕信息[/bold yellow]\n")

    subtitle_count = 0
    style_count = {}

    for shot in storyboard.shots:
        if shot.subtitle:
            subtitle_count += 1
            style = shot.subtitle.style  # SubtitleStyle对象，用.style属性
            style_count[style] = style_count.get(style, 0) + 1

    console.print(f"  有字幕的镜头: {subtitle_count}/{len(storyboard.shots)}")
    console.print(f"  字幕样式分布:")
    for style, count in style_count.items():
        console.print(f"    {style}: {count}次")

    # ==================== 完整画面提示词列表 ====================
    console.print(f"\n[bold yellow]🎨 完整画面提示词列表[/bold yellow]\n")

    for i, shot in enumerate(storyboard.shots, 1):
        console.print(f"[cyan]镜头{i} ({shot.shot_id})[/cyan]")
        console.print(f"  类型: {shot.shot_type.value} | 时长: {shot.duration}s")
        console.print(f"  画面: {shot.visual_prompt}")
        if shot.audio_text:
            console.print(f"  配音: {shot.audio_text}")
        console.print("")


def validate_storyboard(storyboard, total_duration):
    """验证分镜头设计."""
    console.print(f"\n[bold yellow]✓ 分镜头验证[/bold yellow]\n")

    issues = []

    # 1. 时长验证
    actual_duration = sum(shot.duration for shot in storyboard.shots)
    duration_diff = abs(actual_duration - total_duration)
    if duration_diff > 1.0:
        issues.append(f"时长不匹配: 预期{total_duration}s, 实际{actual_duration}s")
    else:
        console.print(f"[green]✓ 时长验证通过: {actual_duration:.1f}s[/green]")

    # 2. 镜头数量验证
    expected_min = int(total_duration / 5)  # 最长5秒/镜头
    expected_max = int(total_duration / 2)  # 最短2秒/镜头
    if storyboard.total_shots < expected_min:
        issues.append(f"镜头数量偏少: {storyboard.total_shots}个 (建议至少{expected_min}个)")
    elif storyboard.total_shots > expected_max:
        issues.append(f"镜头数量偏多: {storyboard.total_shots}个 (建议最多{expected_max}个)")
    else:
        console.print(f"[green]✓ 镜头数量合理: {storyboard.total_shots}个[/green]")

    # 3. 平均镜头时长验证
    avg_duration = actual_duration / storyboard.total_shots
    if avg_duration < 2.0:
        issues.append(f"平均镜头时长过短: {avg_duration:.1f}s (建议2-5s)")
    elif avg_duration > 5.0:
        issues.append(f"平均镜头时长过长: {avg_duration:.1f}s (建议2-5s)")
    else:
        console.print(f"[green]✓ 平均镜头时长合理: {avg_duration:.1f}s[/green]")

    # 4. 镜头类型多样性验证
    shot_types = set(shot.shot_type.value for shot in storyboard.shots)
    if len(shot_types) < 3:
        issues.append(f"镜头类型单一: {shot_types} (建议至少3种类型)")
    else:
        console.print(f"[green]✓ 镜头类型多样: {len(shot_types)}种类型[/green]")

    # 5. 画面描述质量验证
    empty_prompts = sum(1 for shot in storyboard.shots if len(shot.visual_prompt) < 10)
    if empty_prompts > 0:
        issues.append(f"有{empty_prompts}个镜头画面描述过短")
    else:
        console.print(f"[green]✓ 画面描述质量良好[/green]")

    if issues:
        console.print(f"\n[red]发现问题:[/red]")
        for issue in issues:
            console.print(f"  • {issue}")
        return False
    else:
        console.print(f"\n[green bold]✓ 所有验证通过![/green bold]")
        return True


def main():
    """主函数."""
    # 测试案例
    test_cases = [
        {
            "concept": "认知失调",
            "audience": "大学生",
            "duration": 15,
            "style": "douyin_viral",
            "aspect_ratio": "9:16"
        },
    ]

    settings = get_settings()
    console.print(Panel.fit(
        f"[bold]ViDraft 分镜头设计器测试[/bold]\n\n"
        f"测试流程: 文案生成 → 分镜头设计 → 验证\n\n"
        f"缓存: {'启用' if settings.cache.enabled else '禁用'}\n"
        f"镜头规则: {settings.douyin.shot_rules}\n"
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
        console.print(f"[dim]受众: {audience} | 时长: {duration}s | 风格: {style} | 比例: {aspect_ratio}[/dim]")

        try:
            # 第一步：需求分析
            console.print(f"\n{'='*60}")
            console.print(f"[bold cyan]第1步: 需求分析[/bold cyan]")
            console.print(f"{'='*60}\n")

            analyzer = DemandAnalyzer(cache_enabled=True)
            analysis = analyzer.analyze(
                concept=concept,
                target_audience=audience,
                duration=duration,
                use_cache=True,
            )
            console.print(f"[green]✓ 分析完成 - {len(analysis.get('concepts', []))}个核心概念[/green]")

            # 第二步：文案生成
            console.print(f"\n{'='*60}")
            console.print(f"[bold cyan]第2步: 文案生成[/bold cyan]")
            console.print(f"{'='*60}\n")

            writer = ScriptWriter(cache_enabled=True)
            script = writer.generate(
                analysis=analysis,
                duration=duration,
                target_audience=audience,
                style=style,
                use_cache=True,
            )
            console.print(f"[green]✓ 文案生成完成 - {script.word_count}字, {len(script.sections)}个段落[/green]")

            # 第三步：分镜头设计
            console.print(f"\n{'='*60}")
            console.print(f"[bold cyan]第3步: 分镜头设计[/bold cyan]")
            console.print(f"{'='*60}\n")

            designer = StoryboardDesigner(cache_enabled=True)
            storyboard = designer.design(
                script=script,
                aspect_ratio=aspect_ratio,
                use_cache=True,
            )
            console.print(f"[green]✓ 分镜头设计完成 - {storyboard.total_shots}个镜头[/green]")

            # 详细展示
            display_storyboard_detailed(storyboard, script)

            # 验证
            validate_storyboard(storyboard, duration)

            # 保存结果
            console.print(f"\n{Rule(style='dim')}")
            console.print(f"\n[bold yellow]💾 保存结果[/bold yellow]\n")

            output_dir = Path("./outputs/storyboard_test")
            output_dir.mkdir(parents=True, exist_ok=True)

            output_file = output_dir / f"{concept}_{audience}_{duration}s_storyboard.json"

            result = {
                "test_case": test_case,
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
                },
                "storyboard": {
                    "storyboard_id": storyboard.storyboard_id,
                    "script_id": storyboard.script_id,
                    "total_shots": storyboard.total_shots,
                    "aspect_ratio": storyboard.aspect_ratio,
                    "shots": [
                        {
                            "shot_id": s.shot_id,
                            "sequence": s.sequence,
                            "visual_prompt": s.visual_prompt,
                            "video_prompt": s.video_prompt,  # 新增字段
                            "audio_text": s.audio_text,
                            "duration": s.duration,
                            "shot_type": s.shot_type.value,
                            "camera": s.camera,
                            "transition": {
                                "type": s.transition.type.value,
                                "duration": s.transition.duration,
                            },
                            "style_tags": s.style_tags,
                            "subtitle": s.subtitle.model_dump() if s.subtitle else None,  # 转换为字典
                        }
                        for s in storyboard.shots
                    ],
                    "total_duration": storyboard.total_duration,
                    "metadata": storyboard.metadata,
                },
            }

            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            console.print(f"[green]✓ 结果已保存到: {output_file}[/green]")

        except Exception as e:
            console.print(f"\n[red]✗ 测试失败: {e}[/red]")
            import traceback
            console.print(traceback.format_exc())


if __name__ == "__main__":
    main()
