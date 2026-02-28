"""测试分镜头设计器 - 添加详细调试信息."""

import json
import logging
import sys
import time
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler

from src.core.analyzer import DemandAnalyzer
from src.core.script_writer import ScriptWriter
from src.core.storyboard import StoryboardDesigner
from src.config import get_settings

# 设置详细日志
console = Console()
logging.basicConfig(
    level="DEBUG",  # 改为DEBUG级别
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[RichHandler(console=console, rich_tracebacks=True)],
)

logger = logging.getLogger(__name__)


def main():
    """主函数."""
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
    console.print(f"[bold]LLM提供商:[/bold] {getattr(settings, 'llm_provider', 'bailian')}")
    console.print(f"[bold]LLM模型:[/bold] {settings.bailian.llm_model}")
    console.print(f"[bold]超时设置:[/bold] 120秒\n")

    for test_case in test_cases:
        concept = test_case["concept"]
        audience = test_case["audience"]
        duration = test_case["duration"]
        style = test_case["style"]
        aspect_ratio = test_case["aspect_ratio"]

        try:
            # 第一步：需求分析
            console.print(f"\n[bold cyan]第1步: 需求分析[/bold cyan]")
            start = time.time()
            analyzer = DemandAnalyzer(cache_enabled=True)
            analysis = analyzer.analyze(
                concept=concept,
                target_audience=audience,
                duration=duration,
                use_cache=True,
            )
            console.print(f"[green]✓ 完成 ({time.time()-start:.1f}s)[/green]")

            # 第二步：文案生成
            console.print(f"\n[bold cyan]第2步: 文案生成[/bold cyan]")
            start = time.time()
            writer = ScriptWriter(cache_enabled=True)
            script = writer.generate(
                analysis=analysis,
                duration=duration,
                target_audience=audience,
                style=style,
                use_cache=True,
            )
            console.print(f"[green]✓ 完成 ({time.time()-start:.1f}s)[/green]")
            console.print(f"  文案ID: {script.script_id}")
            console.print(f"  段落数: {len(script.sections)}")

            # 第三步：分镜头设计
            console.print(f"\n[bold cyan]第3步: 分镜头设计[/bold cyan]")
            console.print(f"[dim]这可能需要1-2分钟...[/dim]\n")
            start = time.time()

            # 直接查看提示词模板长度
            from pathlib import Path
            prompt_file = Path(__file__).parent.parent / "prompts" / "storyboard_douyin.txt"
            if prompt_file.exists():
                prompt_content = prompt_file.read_text(encoding="utf-8")
                console.print(f"[dim]提示词模板大小: {len(prompt_content)} 字符[/dim]")

            designer = StoryboardDesigner(cache_enabled=True)
            storyboard = designer.design(
                script=script,
                aspect_ratio=aspect_ratio,
                use_cache=True,
            )

            elapsed = time.time() - start
            console.print(f"\n[green]✓ 完成 ({elapsed:.1f}s)[/green]")
            console.print(f"  分镜头ID: {storyboard.storyboard_id}")
            console.print(f"  镜头数: {storyboard.total_shots}")

            # 显示前3个镜头
            console.print(f"\n[bold]前3个镜头预览:[/bold]")
            for shot in storyboard.shots[:3]:
                console.print(f"\n[cyan]镜头{shot.sequence}:[/cyan]")
                console.print(f"  类型: {shot.shot_type.value}")
                console.print(f"  时长: {shot.duration}s")
                console.print(f"  画面: {shot.visual_prompt[:80]}...")

            # 保存结果
            output_dir = Path("./outputs/storyboard_debug")
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"{concept}_debug.json"

            result = {
                "concept": concept,
                "script": {
                    "script_id": script.script_id,
                    "title": script.title,
                    "total_duration": script.total_duration,
                },
                "storyboard": {
                    "storyboard_id": storyboard.storyboard_id,
                    "total_shots": storyboard.total_shots,
                    "shots": [
                        {
                            "shot_id": s.shot_id,
                            "sequence": s.sequence,
                            "visual_prompt": s.visual_prompt,
                            "duration": s.duration,
                            "shot_type": s.shot_type.value,
                        }
                        for s in storyboard.shots
                    ],
                },
            }

            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            console.print(f"\n[green]✓ 结果已保存: {output_file}[/green]")

        except KeyboardInterrupt:
            console.print(f"\n[yellow]用户中断[/yellow]")
            sys.exit(1)
        except Exception as e:
            console.print(f"\n[red]✗ 错误: {e}[/red]")
            import traceback
            traceback.print_exc()
            sys.exit(1)


if __name__ == "__main__":
    main()
