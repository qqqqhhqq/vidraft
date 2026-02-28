"""生成手表理论视频."""

import asyncio
import logging

from rich.console import Console
from rich.logging import RichHandler

from src.core.orchestrator import WorkflowOrchestrator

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
    console.print("\n[bold cyan]🎬 生成手表理论视频[/bold cyan]\n")

    # 初始化编排器
    orchestrator = WorkflowOrchestrator(
        cache_enabled=True,
        keep_intermediate=False,
    )

    # 生成视频
    result = await orchestrator.generate(
        concept="手表理论",
        duration=30,
        style="douyin_viral",
        audience="大学生",
        platform="douyin",
    )

    # 显示结果
    if result["status"] == "completed":
        console.print(f"\n[green bold]✅ 视频生成完成！[/green bold]\n")
        console.print(f"📂 输出文件: {result['output_path']}\n")
        console.print(f"📊 元数据: {result.get('metadata', {})}\n")
    else:
        console.print(f"\n[red bold]❌ 生成失败[/red bold]\n")
        console.print(f"错误: {result.get('error')}\n")


if __name__ == "__main__":
    asyncio.run(main())
