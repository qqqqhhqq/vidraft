"""ViDraft CLI entry point."""

import logging
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.logging import RichHandler

from src.config import get_settings

console = Console()


def setup_logging(level: str = "INFO") -> None:
    """设置日志."""
    logging.basicConfig(
        level=level,
        format="%(message)s",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )


@click.group()
@click.version_option(version="0.1.0", prog_name="vidraft")
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    help="配置文件路径",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="详细输出",
)
@click.option(
    "--quiet",
    "-q",
    is_flag=True,
    help="静默模式",
)
@click.pass_context
def cli(ctx: click.Context, config: Optional[str], verbose: bool, quiet: bool) -> None:
    """ViDraft - AI视频生成工作流工具 (抖音教育视频自动化生产)."""
    # 设置日志级别
    if verbose:
        log_level = "DEBUG"
    elif quiet:
        log_level = "ERROR"
    else:
        log_level = "INFO"

    setup_logging(log_level)

    # 加载配置
    try:
        settings = get_settings(config)
        ctx.ensure_object(dict)
        ctx.obj["settings"] = settings
    except FileNotFoundError as e:
        console.print(f"[red]错误: {e}[/red]")
        console.print(
            "[yellow]请确保config.yaml文件存在，或设置BAILIAN_API_KEY环境变量[/yellow]"
        )
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]配置加载失败: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.argument("concept")
@click.option(
    "--duration",
    "-d",
    type=click.IntRange(15, 60),
    default=60,
    help="视频时长(秒): 15/30/60",
)
@click.option(
    "--style",
    "-s",
    type=click.Choice(["douyin_viral", "educational", "animation"], case_sensitive=False),
    default="douyin_viral",
    help="视频风格",
)
@click.option(
    "--audience",
    "-a",
    default="大学生",
    help="目标受众",
)
@click.option(
    "--platform",
    "-p",
    default="douyin",
    help="目标平台",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="输出文件路径",
)
@click.option(
    "--keep-intermediate",
    is_flag=True,
    help="保留中间文件",
)
@click.option(
    "--no-cache",
    is_flag=True,
    help="禁用缓存",
)
@click.pass_context
def generate(
    ctx: click.Context,
    concept: str,
    duration: int,
    style: str,
    audience: str,
    platform: str,
    output: Optional[str],
    keep_intermediate: bool,
    no_cache: bool,
) -> None:
    """生成抖音教育视频 (核心命令 - 端到端)."""
    import asyncio

    from src.core.orchestrator import WorkflowOrchestrator

    console.print(f"\n[bold cyan]🎬 ViDraft 抖音视频生成[/bold cyan]\n")
    console.print(f"[dim]概念:[/dim] {concept}")
    console.print(f"[dim]时长:[/dim] {duration}秒")
    console.print(f"[dim]风格:[/dim] {style}")
    console.print(f"[dim]平台:[/dim] {platform}")
    console.print(f"[dim]受众:[/dim] {audience}\n")

    try:
        # 创建编排器
        orchestrator = WorkflowOrchestrator(
            cache_enabled=not no_cache,
            keep_intermediate=keep_intermediate,
        )

        # 执行生成
        console.print("[bold blue]🚀 开始端到端生成...[/bold blue]\n")

        result = orchestrator.generate_sync(
            concept=concept,
            duration=duration,
            style=style,
            audience=audience,
            output_path=output,
        )

        # 显示结果
        if result["status"] == "completed":
            console.print(f"\n[green]✅ 生成成功![/green]")
            console.print(f"[dim]输出文件: {result['output_path']}[/dim]")

            # 保存元数据
            metadata_path = Path(result["output_path"]).parent / f"{Path(result['output_path']).stem}_metadata.json"
            with open(metadata_path, "w", encoding="utf-8") as f:
                import json
                json.dump(result["metadata"], f, ensure_ascii=False, indent=2)

            console.print(f"[dim]元数据: {metadata_path}[/dim]")
        else:
            console.print(f"\n[red]❌ 生成失败[/red]")
            console.print(f"[dim]错误: {result.get('error', '未知错误')}[/dim]")

    except Exception as e:
        console.print(f"\n[red]❌ 执行失败: {e}[/red]")
        import traceback
        console.print(traceback.format_exc())
        raise click.Abort()


@cli.command()
@click.argument("concept")
@click.option(
    "--duration",
    "-d",
    type=click.IntRange(15, 60),
    default=60,
    help="视频时长(秒)",
)
@click.option(
    "--audience",
    "-a",
    default="大学生",
    help="目标受众",
)
@click.option(
    "--style",
    "-s",
    type=click.Choice(["douyin_viral", "educational", "animation"], case_sensitive=False),
    default="douyin_viral",
    help="视频风格",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="输出文件路径",
)
@click.option(
    "--no-cache",
    is_flag=True,
    help="禁用缓存",
)
@click.pass_context
def script(
    ctx: click.Context,
    concept: str,
    duration: int,
    audience: str,
    style: str,
    output: Optional[str],
    no_cache: bool,
) -> None:
    """仅生成文案."""
    import json

    from rich.panel import Panel
    from src.core.analyzer import DemandAnalyzer
    from src.core.script_writer import ScriptWriter

    console.print(f"\n[bold cyan]📝 文案生成[/bold cyan]\n")
    console.print(f"[dim]概念:[/dim] {concept}")
    console.print(f"[dim]时长:[/dim] {duration}秒")
    console.print(f"[dim]受众:[/dim] {audience}")
    console.print(f"[dim]风格:[/dim] {style}\n")

    try:
        # 需求分析
        console.print("[bold blue]🔍 第1步: 需求分析...[/bold blue]")
        analyzer = DemandAnalyzer(cache_enabled=not no_cache)
        analysis = analyzer.analyze(concept, audience, duration, use_cache=not no_cache)

        console.print(f"  ✓ 识别了 {len(analysis.get('concepts', []))} 个核心概念")
        console.print(f"  ✓ 叙事结构: {analysis['narrative_structure']['type']}")

        # 文案生成
        console.print("\n[bold blue]✍️  第2步: 文案生成...[/bold blue]")
        writer = ScriptWriter(cache_enabled=not no_cache)
        script_obj = writer.generate(analysis, duration, audience, style, use_cache=not no_cache)

        console.print(f"  ✓ 标题: {script_obj.title}")
        console.print(f"  ✓ 字数: {script_obj.word_count}字")
        console.print(f"  ✓ 段落: {len(script_obj.sections)}个")

        # 输出抖音元数据
        if script_obj.douyin_metadata:
            console.print("\n[bold yellow]📱 抖音元数据:[/bold yellow]")
            console.print(f"  建议标题: {script_obj.douyin_metadata.suggested_title}")
            console.print(f"  话题标签: {' '.join(script_obj.douyin_metadata.hashtags)}")
            console.print(f"  封面文字: {script_obj.douyin_metadata.cover_text}")

        # 保存结果
        if output:
            output_path = Path(output)
        else:
            output_path = Path("./outputs/scripts") / f"{concept}_{duration}s.json"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        result = {
            "concept": concept,
            "analysis": analysis,
            "script": {
                "script_id": script_obj.script_id,
                "title": script_obj.title,
                "total_duration": script_obj.total_duration,
                "word_count": script_obj.word_count,
                "sections": [
                    {
                        "section_id": s.section_id,
                        "type": s.type.value,
                        "content": s.content,
                        "duration": s.duration,
                        "visual_cue": s.visual_cue,
                        "subtitle_style": s.subtitle_style,
                    }
                    for s in script_obj.sections
                ],
                "full_text": script_obj.full_text,
                "douyin_metadata": (
                    {
                        "suggested_title": script_obj.douyin_metadata.suggested_title,
                        "description": script_obj.douyin_metadata.description,
                        "hashtags": script_obj.douyin_metadata.hashtags,
                        "cover_text": script_obj.douyin_metadata.cover_text,
                    }
                    if script_obj.douyin_metadata
                    else None
                ),
            },
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        console.print(f"\n[green]✅ 文案已保存到: {output_path}[/green]")

        # 显示文案预览
        console.print("\n[bold]📄 文案预览:[/bold]")
        for section in script_obj.sections:
            console.print(
                f"[dim][{section.type.value}][/dim] {section.content[:50]}..."
            )

    except Exception as e:
        console.print(f"\n[red]❌ 错误: {e}[/red]")
        import traceback

        console.print(traceback.format_exc())
        raise click.Abort()


@cli.command("storyboard")
@click.argument("script_json")
@click.option(
    "--aspect-ratio",
    "-a",
    default="9:16",
    help="画面比例 (默认: 9:16抖音竖屏)",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="输出文件路径",
)
@click.option(
    "--no-cache",
    is_flag=True,
    help="禁用缓存",
)
@click.pass_context
def storyboard_cmd(
    ctx: click.Context,
    script_json: str,
    aspect_ratio: str,
    output: Optional[str],
    no_cache: bool,
) -> None:
    """从文案生成分镜头脚本."""
    import json

    from rich.panel import Panel
    from rich.table import Table
    from src.core.storyboard import StoryboardDesigner
    from src.models import DouyinScript

    console.print(f"\n[bold cyan]🎬 分镜头设计[/bold cyan]\n")
    console.print(f"[dim]文案文件:[/dim] {script_json}")
    console.print(f"[dim]画面比例:[/dim] {aspect_ratio}\n")

    try:
        # 加载文案
        script_path = Path(script_json)
        if not script_path.exists():
            console.print(f"[red]❌ 文案文件不存在: {script_json}[/red]")
            raise click.Abort()

        with open(script_path, encoding="utf-8") as f:
            script_data = json.load(f)

        # 解析文案
        script_dict = script_data["script"]
        sections_data = script_dict["sections"]

        sections = []
        from src.models import Section, SectionType
        for s in sections_data:
            section = Section(
                section_id=s["section_id"],
                type=SectionType(s["type"]),
                content=s["content"],
                duration=s["duration"],
                visual_cue=s["visual_cue"],
                subtitle_style=s["subtitle_style"],
            )
            sections.append(section)

        script = DouyinScript(
            script_id=script_dict["script_id"],
            title=script_dict["title"],
            total_duration=script_dict["total_duration"],
            word_count=script_dict["word_count"],
            sections=sections,
            full_text=script_dict["full_text"],
        )

        console.print(f"[bold blue]📋 文案信息:[/bold blue]")
        console.print(f"  标题: {script.title}")
        console.print(f"  时长: {script.total_duration}秒")
        console.print(f"  段落: {len(script.sections)}个")

        # 设计分镜头
        console.print(f"\n[bold blue]🎬 设计分镜头...[/bold blue]")
        designer = StoryboardDesigner(cache_enabled=not no_cache)
        storyboard = designer.design(script, aspect_ratio=aspect_ratio, use_cache=not no_cache)

        console.print(f"  ✓ 镜头数量: {storyboard.total_shots}个")
        console.print(f"  ✓ 平均时长: {storyboard.total_duration / storyboard.total_shots:.1f}秒/镜头")
        console.print(f"  ✓ 画面比例: {storyboard.aspect_ratio}")

        # 显示镜头信息
        console.print(f"\n[bold]📹 镜头列表:[/bold]")
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("序号", style="dim", width=6)
        table.add_column("时长", style="dim", width=8)
        table.add_column("类型", style="dim", width=12)
        table.add_column("画面描述", width=50)

        for shot in storyboard.shots[:10]:  # 只显示前10个
            table.add_row(
                f"{shot.sequence}",
                f"{shot.duration:.1f}s",
                shot.shot_type.value,
                shot.visual_prompt[:40] + "..." if len(shot.visual_prompt) > 40 else shot.visual_prompt,
            )

        if len(storyboard.shots) > 10:
            table.add_row("...", "...", "...", f"(还有{len(storyboard.shots) - 10}个镜头)")

        console.print(table)

        # 保存结果
        if output:
            output_path = Path(output)
        else:
            output_path = Path("./outputs/storyboards") / f"{script.script_id}_storyboard.json"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        result = {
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

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        console.print(f"\n[green]✅ 分镜头已保存到: {output_path}[/green]")

        # 显示统计信息
        console.print(Panel.fit(
            f"📊 分镜头统计\n\n"
            f"总镜头数: {storyboard.total_shots}\n"
            f"总时长: {storyboard.total_duration:.1f}秒\n"
            f"平均时长: {storyboard.total_duration / storyboard.total_shots:.1f}秒\n"
            f"画面比例: {storyboard.aspect_ratio}",
            title="统计信息",
            border_style="blue",
        ))

    except Exception as e:
        console.print(f"\n[red]❌ 错误: {e}[/red]")
        import traceback
        console.print(traceback.format_exc())
        raise click.Abort()


@cli.command()
@click.argument("storyboard_json")
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="输出视频路径",
)
@click.pass_context
def render(ctx: click.Context, storyboard_json: str, output: Optional[str]) -> None:
    """从已有分镜头生成视频（端到端）."""
    import asyncio
    import json

    from src.core.orchestrator import WorkflowOrchestrator

    console.print(f"\n[bold cyan]🎬 视频渲染 - 端到端生成[/bold cyan]\n")
    console.print(f"[dim]分镜头:[/dim] {storyboard_json}\n")

    try:
        # 加载分镜头文件
        with open(storyboard_json, encoding="utf-8") as f:
            storyboard_data = json.load(f)

        # 创建编排器
        orchestrator = WorkflowOrchestrator(
            cache_enabled=not ctx.obj.get("no_cache", False),
            keep_intermediate=ctx.obj.get("keep_intermediate", False),
        )

        # 模拟完整流程（从分镜头到视频）
        # 在实际场景中，这需要生成视频和音频
        # 这里我们显示信息和预期输出

        console.print("[bold blue]📋 分镜头信息:[/bold blue]")
        console.print(f"  总镜头数: {storyboard_data.get('total_shots', 0)}")
        console.print(f"  总时长: {storyboard_data.get('total_duration', 0)}秒")
        console.print(f"  画面比例: {storyboard_data.get('aspect_ratio', '9:16')}")

        console.print(f"\n[yellow]⚠️  注意: 完整的视频生成需要:[/yellow]")
        console.print("  1. 生成视频片段（调用万相API）")
        console.print("  2. 生成音频片段（调用TTS API）")
        console.print("  3. 下载并组装视频")
        console.print("  4. 添加字幕和转场")

        console.print(f"\n[dim]💡 提示: 使用 'vidraft generate' 命令进行完整生成[/dim]")

    except FileNotFoundError:
        console.print(f"[red]❌ 错误: 文件不存在: {storyboard_json}[/red]")
        raise click.Abort()
    except Exception as e:
        console.print(f"\n[red]❌ 错误: {e}[/red]")
        raise click.Abort()


@cli.group()
def config() -> None:
    """配置管理."""


@config.command("list")
@click.pass_context
def config_list(ctx: click.Context) -> None:
    """列出所有配置."""
    settings = ctx.obj["settings"]

    console.print("\n[bold cyan]⚙️  当前配置[/bold cyan]\n")

    console.print("[bold]百炼平台:[/bold]")
    console.print(f"  LLM模型: {settings.bailian.llm_model}")
    console.print(f"  视频模型: {settings.bailian.video_model}")
    console.print(f"  最大并发: {settings.bailian.max_concurrent}")

    console.print("\n[bold]视频配置:[/bold]")
    console.print(f"  分辨率: {settings.video.aspect_ratio}")
    console.print(f"  时长: {settings.video.default_duration}秒")
    console.print(f"  风格: {settings.video.style}")

    console.print("\n[bold]抖音配置:[/bold]")
    console.print(f"  输出规格: {settings.douyin.output_specs.resolution}")
    console.print(f"  编码: {settings.douyin.output_specs.codec}")
    console.print(f"  镜头规则: {settings.douyin.shot_rules}")

    console.print("\n[bold]输出配置:[/bold]")
    console.print(f"  基础目录: {settings.output.base_dir}")
    console.print(f"  保留中间文件: {settings.output.keep_intermediate}")

    console.print("\n[bold]缓存配置:[/bold]")
    console.print(f"  启用: {settings.cache.enabled}")
    console.print(f"  目录: {settings.cache.dir}")


@config.command("set")
@click.argument("key")
@click.argument("value")
@click.pass_context
def config_set(ctx: click.Context, key: str, value: str) -> None:
    """设置配置项."""
    console.print(f"\n[yellow]配置设置功能正在开发中...[/yellow]")
    console.print(f"[dim]键: {key}, 值: {value}[/dim]")


@cli.group()
def cache() -> None:
    """缓存管理."""


@cache.command("stats")
@click.pass_context
def cache_stats(ctx: click.Context) -> None:
    """查看缓存统计."""
    settings = ctx.obj["settings"]

    if not settings.cache.enabled:
        console.print("[yellow]缓存未启用[/yellow]")
        return

    console.print("\n[bold cyan]💾 缓存统计[/bold cyan]\n")

    # 统计各缓存目录的文件数量
    from pathlib import Path

    cache_dirs = {
        "需求分析": settings.cache.analysis_dir,
        "文案": settings.cache.scripts_dir,
        "分镜头": settings.cache.storyboards_dir,
        "视频片段": settings.cache.clips_dir,
        "音频": settings.cache.audio_dir,
    }

    total_files = 0
    total_size = 0

    for name, dir_path in cache_dirs.items():
        path = Path(dir_path)
        if path.exists():
            files = list(path.rglob("*"))
            count = len([f for f in files if f.is_file()])
            size = sum(f.stat().st_size for f in files if f.is_file())
            total_files += count
            total_size += size

            console.print(f"{name}: {count} 文件, {_format_size(size)}")
        else:
            console.print(f"{name}: 0 文件, 0 B")

    console.print(f"\n[bold]总计:[/bold] {total_files} 文件, {_format_size(total_size)}")


@cache.command("clear")
@click.option(
    "--confirm",
    is_flag=True,
    help="确认清除",
)
@click.pass_context
def cache_clear(ctx: click.Context, confirm: bool) -> None:
    """清除缓存."""
    import shutil

    settings = ctx.obj["settings"]

    if not settings.cache.enabled:
        console.print("[yellow]缓存未启用[/yellow]")
        return

    if not confirm:
        console.print("[yellow]请使用 --confirm 选项确认清除缓存[/yellow]")
        return

    cache_dir = Path(settings.cache.dir)
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        console.print("[green]✓ 缓存已清除[/green]")
    else:
        console.print("[yellow]缓存目录不存在[/yellow]")


from src.commands import douyin

# 将douyin命令组添加到CLI
cli.add_command(douyin)


def _format_size(size_bytes: int) -> str:
    """格式化文件大小."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


if __name__ == "__main__":
    cli()
