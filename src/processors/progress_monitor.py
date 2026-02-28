"""Progress monitoring for workflow execution."""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Optional

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeRemainingColumn,
)
from rich.table import Table

from src.core.orchestration import StageProgress, WorkflowState

logger = logging.getLogger(__name__)

console = Console()


@dataclass
class StageInfo:
    """阶段信息."""

    name: str
    description: str
    status: StageProgress = StageProgress.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def duration(self) -> Optional[float]:
        """获取阶段耗时（秒）."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None


class ProgressMonitor:
    """进度监控器."""

    def __init__(self, total_stages: int = 6):
        """初始化进度监控器.

        Args:
            total_stages: 总阶段数
        """
        self.total_stages = total_stages
        self.stages: dict[str, StageInfo] = {}
        self.current_state = WorkflowState.INIT
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self._callbacks: list[Callable] = []

        # 初始化阶段
        self._init_stages()

    def _init_stages(self) -> None:
        """初始化阶段信息."""
        self.stages = {
            "analysis": StageInfo("需求分析", "分析抖音话题热度..."),
            "script": StageInfo("文案生成", "生成爆款文案..."),
            "storyboard": StageInfo("分镜头设计", "设计抖音分镜（9:16）..."),
            "video": StageInfo("视频生成", "生成视频片段..."),
            "audio": StageInfo("音频生成", "生成抖音配音..."),
            "assemble": StageInfo("视频组装", "合成抖音视频（1080x1920）..."),
        }

    def start_stage(self, stage_name: str) -> None:
        """开始一个阶段.

        Args:
            stage_name: 阶段名称
        """
        if stage_name in self.stages:
            stage = self.stages[stage_name]
            stage.status = StageProgress.IN_PROGRESS
            stage.start_time = datetime.now()
            stage.error = None

            logger.info(f"开始阶段: {stage.name}")

            # 触发回调
            self._notify_callbacks("stage_start", stage_name, stage)

    def complete_stage(self, stage_name: str, metadata: Optional[dict] = None) -> None:
        """完成一个阶段.

        Args:
            stage_name: 阶段名称
            metadata: 元数据
        """
        if stage_name in self.stages:
            stage = self.stages[stage_name]
            stage.status = StageProgress.COMPLETED
            stage.end_time = datetime.now()

            if metadata:
                stage.metadata.update(metadata)

            duration_str = f"{stage.duration:.1f}" if stage.duration is not None else "N/A"
            logger.info(f"阶段完成: {stage.name} (耗时: {duration_str}秒)")

            # 触发回调
            self._notify_callbacks("stage_complete", stage_name, stage)

    def fail_stage(self, stage_name: str, error: str) -> None:
        """标记阶段失败.

        Args:
            stage_name: 阶段名称
            error: 错误信息
        """
        if stage_name in self.stages:
            stage = self.stages[stage_name]
            stage.status = StageProgress.FAILED
            stage.end_time = datetime.now()
            stage.error = error

            logger.error(f"阶段失败: {stage.name} - {error}")

            # 触发回调
            self._notify_callbacks("stage_failed", stage_name, stage)

    def skip_stage(self, stage_name: str, reason: str = "") -> None:
        """跳过一个阶段.

        Args:
            stage_name: 阶段名称
            reason: 跳过原因
        """
        if stage_name in self.stages:
            stage = self.stages[stage_name]
            stage.status = StageProgress.SKIPPED
            stage.end_time = datetime.now()
            stage.metadata["skip_reason"] = reason

            logger.info(f"阶段跳过: {stage.name} - {reason}")

            # 触发回调
            self._notify_callbacks("stage_skip", stage_name, stage)

    def update_progress(self, stage_name: str, progress: int, total: int) -> None:
        """更新阶段内的进度.

        Args:
            stage_name: 阶段名称
            progress: 当前进度
            total: 总数
        """
        if stage_name in self.stages:
            stage = self.stages[stage_name]
            stage.metadata["progress"] = progress
            stage.metadata["total"] = total

            # 触发回调
            self._notify_callbacks("progress", stage_name, stage)

    def set_state(self, state: WorkflowState) -> None:
        """设置工作流状态.

        Args:
            state: 工作流状态
        """
        self.current_state = state

        if state == WorkflowState.INIT:
            self.start_time = datetime.now()
        elif state in [WorkflowState.COMPLETED, WorkflowState.FAILED, WorkflowState.CANCELLED]:
            self.end_time = datetime.now()

        # 触发回调
        self._notify_callbacks("state_change", None, state)

    def register_callback(self, callback: Callable) -> None:
        """注册进度回调.

        Args:
            callback: 回调函数
        """
        self._callbacks.append(callback)

    def _notify_callbacks(self, event_type: str, stage_name: Optional[str], data: Any) -> None:
        """通知所有回调.

        Args:
            event_type: 事件类型
            stage_name: 阶段名称
            data: 事件数据
        """
        for callback in self._callbacks:
            try:
                callback(event_type, stage_name, data)
            except Exception as e:
                logger.error(f"回调执行失败: {e}")

    def display_summary(self) -> None:
        """显示进度摘要."""
        if not self.start_time:
            return

        total_duration = (
            (self.end_time or datetime.now()) - self.start_time
        ).total_seconds()

        # 创建汇总表格
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("阶段", style="dim")
        table.add_column("状态", width=10)
        table.add_column("耗时", justify="right")
        table.add_column("备注")

        for stage_name, stage in self.stages.items():
            # 状态图标
            status_icon = {
                StageProgress.PENDING: "⏳",
                StageProgress.IN_PROGRESS: "🔄",
                StageProgress.COMPLETED: "✅",
                StageProgress.FAILED: "❌",
                StageProgress.SKIPPED: "⏭️ ",
            }.get(stage.status, "❓")

            # 耗时
            duration_str = f"{stage.duration:.1f}s" if stage.duration else "-"

            # 备注
            note = ""
            if stage.error:
                note = f"[red]{stage.error}[/red]"
            elif stage.metadata.get("skip_reason"):
                note = f"[dim]{stage.metadata['skip_reason']}[/dim]"

            table.add_row(stage.name, f"{status_icon} {stage.status.value}", duration_str, note)

        console.print("\n")
        console.print(table)

        # 总计
        completed = sum(1 for s in self.stages.values() if s.status == StageProgress.COMPLETED)
        failed = sum(1 for s in self.stages.values() if s.status == StageProgress.FAILED)

        console.print(f"\n总计: {completed}/{len(self.stages)} 阶段完成, {failed} 失败, 耗时 {total_duration:.1f}秒")

    def get_stage_progress(self, stage_name: str) -> Optional[StageInfo]:
        """获取阶段进度.

        Args:
            stage_name: 阶段名称

        Returns:
            阶段信息
        """
        return self.stages.get(stage_name)

    def get_completion_percentage(self) -> float:
        """获取完成百分比.

        Returns:
            完成百分比 (0-100)
        """
        if not self.stages:
            return 0.0

        weights = {
            "analysis": 15,
            "script": 20,
            "storyboard": 15,
            "video": 25,
            "audio": 10,
            "assemble": 15,
        }

        total_weight = sum(weights.values())
        completed_weight = 0.0

        for stage_name, stage in self.stages.items():
            if stage.status == StageProgress.COMPLETED:
                completed_weight += weights.get(stage_name, 0)
            elif stage.status == StageProgress.IN_PROGRESS:
                completed_weight += weights.get(stage_name, 0) * 0.5  # 假设50%完成

        return (completed_weight / total_weight * 100) if total_weight > 0 else 0.0


class RichProgressMonitor:
    """Rich进度条监控."""

    def __init__(self):
        """初始化Rich进度监控."""
        self.progress: Optional[Progress] = None
        self.tasks: dict[str, Any] = {}

    def start(self) -> None:
        """启动进度条."""
        self.progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console,
        )

        self.progress.start()

    def add_task(self, task_id: str, description: str, total: int = 100) -> None:
        """添加任务.

        Args:
            task_id: 任务ID
            description: 描述
            total: 总数
        """
        if self.progress:
            task = self.progress.add_task(description, total=total)
            self.tasks[task_id] = task

    def update_task(self, task_id: str, advance: int = 1) -> None:
        """更新任务进度.

        Args:
            task_id: 任务ID
            advance: 前进步数
        """
        if self.progress and task_id in self.tasks:
            self.progress.update(self.tasks[task_id], advance=advance)

    def update_task_description(self, task_id: str, description: str) -> None:
        """更新任务描述.

        Args:
            task_id: 任务ID
            description: 新描述
        """
        if self.progress and task_id in self.tasks:
            self.progress.update(self.tasks[task_id], description=description)

    def complete_task(self, task_id: str) -> None:
        """完成任务.

        Args:
            task_id: 任务ID
        """
        if self.progress and task_id in self.tasks:
            self.progress.update(self.tasks[task_id], completed=True)

    def stop(self) -> None:
        """停止进度条."""
        if self.progress:
            self.progress.stop()


__all__ = ["ProgressMonitor", "RichProgressMonitor", "StageInfo"]
