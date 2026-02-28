"""
万相2.6 i2v 视频生成客户端
基于官方文档实现: https://help.aliyun.com/zh/model-studio/image-to-video-api-reference
"""

import asyncio
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass
import requests
import httpx


@dataclass
class VideoGenerationConfig:
    """视频生成配置"""
    model: str = "wan2.6-i2v-flash"  # 使用flash版本，性价比高
    resolution: str = "720P"  # 720P 或 1080P
    duration: int = 3  # 2-15秒（抖音建议2-5秒）
    prompt_extend: bool = True  # 智能改写prompt
    enable_audio: bool = False  # 是否生成有声视频（需要audio_url）
    shot_type: str = "single"  # single 或 multi（多镜头模式）


@dataclass
class VideoGenerationResult:
    """视频生成结果"""
    task_id: str
    status: str  # PENDING, RUNNING, SUCCEEDED, FAILED
    video_url: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = None


class WanxiangVideoClient:
    """万相2.6 i2v 客户端"""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://dashscope.aliyuncs.com/api/v1"
    ):
        self.api_key = api_key
        self.base_url = base_url

    def generate_video(
        self,
        prompt: str,
        img_url: str,
        config: Optional[VideoGenerationConfig] = None,
        audio_url: Optional[str] = None,
        timeout: int = 30
    ) -> VideoGenerationResult:
        """
        创建视频生成任务

        Args:
            prompt: 画面描述文本
            img_url: 首帧图像URL（必须是公网可访问的URL）
            config: 生成配置
            audio_url: 音频URL（可选，仅当config.enable_audio=True时需要）
            timeout: 请求超时时间（秒）

        Returns:
            VideoGenerationResult: 包含task_id的结果对象

        Raises:
            ValueError: 参数校验失败
            requests.HTTPError: API请求失败
        """
        if config is None:
            config = VideoGenerationConfig()

        # 参数校验
        self._validate_params(prompt, img_url, audio_url, config)

        # 构建请求
        url = f"{self.base_url}/services/aigc/video-generation/video-synthesis"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "X-DashScope-Async": "enable",  # 异步调用必须
            "Content-Type": "application/json"
        }

        payload = {
            "model": config.model,
            "input": {
                "prompt": prompt,
                "img_url": img_url
            },
            "parameters": {
                "resolution": config.resolution,
                "duration": config.duration,
                "prompt_extend": config.prompt_extend,
                "shot_type": config.shot_type
            }
        }

        # 添加音频（可选）
        if config.enable_audio:
            if audio_url is None:
                raise ValueError("enable_audio=True 时必须提供 audio_url")
            payload["input"]["audio_url"] = audio_url
            payload["parameters"]["audio"] = True

        try:
            # 发送请求
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=timeout
            )

            # 检查HTTP状态码
            response.raise_for_status()

            # 解析响应
            data = response.json()

            if "output" not in data or "task_id" not in data["output"]:
                raise ValueError(f"API响应格式异常: {data}")

            return VideoGenerationResult(
                task_id=data["output"]["task_id"],
                status=data["output"]["task_status"],
                metadata={
                    "request_id": data.get("request_id"),
                    "created_at": time.time()
                }
            )

        except requests.HTTPError as e:
            # 解析错误信息
            error_msg = f"HTTP错误: {e}"
            try:
                error_data = e.response.json()
                if "message" in error_data:
                    error_msg = error_data["message"]
                elif "code" in error_data:
                    error_msg = f"错误码: {error_data.get('code')}, 信息: {error_data.get('message')}"
            except:
                pass

            raise requests.HTTPError(error_msg) from e

    def get_task_status(
        self,
        task_id: str,
        timeout: int = 10
    ) -> VideoGenerationResult:
        """查询任务状态"""
        url = f"{self.base_url}/tasks/{task_id}"
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }

        try:
            response = requests.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()

            data = response.json()

            output = data.get("output", {})
            result = VideoGenerationResult(
                task_id=task_id,
                status=output.get("task_status", "UNKNOWN"),
                metadata={"request_id": data.get("request_id")}
            )

            # 如果任务成功，提取视频URL
            if output.get("task_status") == "SUCCEEDED":
                result.video_url = output.get("video_url")
                # 提取其他元数据
                if "video_url" in output:
                    result.metadata = result.metadata or {}
                    result.metadata.update({
                        "video_url": output["video_url"],
                        "video_duration": output.get("video_duration"),
                        "width": output.get("width"),
                        "height": output.get("height")
                    })

            # 如果任务失败，提取错误信息
            elif output.get("task_status") == "FAILED":
                result.error_message = output.get("message", "未知错误")

            return result

        except requests.HTTPError as e:
            error_msg = f"查询任务状态失败: {e}"
            try:
                error_data = e.response.json()
                if "message" in error_data:
                    error_msg = error_data["message"]
            except:
                pass
            raise requests.HTTPError(error_msg) from e

    def wait_for_completion(
        self,
        task_id: str,
        check_interval: int = 15,
        max_wait_time: int = 600,
        timeout: int = 10
    ) -> VideoGenerationResult:
        """
        等待任务完成

        Args:
            task_id: 任务ID
            check_interval: 轮询间隔（秒），建议15秒
            max_wait_time: 最大等待时间（秒）
            timeout: 单次请求超时时间（秒）

        Returns:
            VideoGenerationResult: 最终结果

        Raises:
            TimeoutError: 等待超时
            requests.HTTPError: API请求失败
        """
        start_time = time.time()

        while time.time() - start_time < max_wait_time:
            result = self.get_task_status(task_id, timeout=timeout)

            if result.status == "SUCCEEDED":
                print(f"✅ 任务完成: {task_id}")
                return result
            elif result.status == "FAILED":
                error_msg = result.error_message or "任务失败"
                raise requests.HTTPError(f"视频生成失败: {error_msg}")
            elif result.status in ["PENDING", "RUNNING"]:
                elapsed = int(time.time() - start_time)
                print(f"⏳ 任务进行中... {task_id} (已等待 {elapsed}秒)")
            else:
                print(f"⚠️  未知状态: {result.status}")

            time.sleep(check_interval)

        raise TimeoutError(
            f"任务超时: {task_id}, "
            f"已等待 {max_wait_time} 秒"
        )

    def _validate_params(
        self,
        prompt: str,
        img_url: str,
        audio_url: Optional[str],
        config: VideoGenerationConfig
    ):
        """参数校验"""
        if not prompt or not prompt.strip():
            raise ValueError("prompt 不能为空")

        if not img_url or not img_url.strip():
            raise ValueError("img_url 不能为空")

        if not img_url.startswith(("http://", "https://")):
            raise ValueError("img_url 必须是有效的URL")

        if config.duration < 2 or config.duration > 15:
            raise ValueError("duration 必须在 2-15 秒之间")

        if config.resolution not in ["480P", "720P", "1080P"]:
            raise ValueError("resolution 必须是 480P, 720P 或 1080P")

        if config.shot_type not in ["single", "multi"]:
            raise ValueError("shot_type 必须是 single 或 multi")

        if config.enable_audio and not audio_url:
            raise ValueError("enable_audio=True 时必须提供 audio_url")

        if audio_url and not audio_url.startswith(("http://", "https://")):
            raise ValueError("audio_url 必须是有效的URL")


# 使用示例
def example_usage():
    """使用示例"""
    import os

    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("❌ 请设置环境变量 DASHSCOPE_API_KEY")
        return

    client = WanxiangVideoClient(api_key)

    # 抖音风格的配置
    config = VideoGenerationConfig(
        model="wan2.6-i2v-flash",
        resolution="720P",
        duration=3,  # 抖音建议2-5秒
        prompt_extend=True,
        enable_audio=False,  # 先不生成音频，后面用TTS
        shot_type="single"
    )

    try:
        # 创建任务
        print("📤 创建视频生成任务...")
        result = client.generate_video(
            prompt="竖屏构图，人物困惑表情特写，高对比度，抖音风格，快速剪辑，居中构图，上下留白放字幕",
            img_url="https://help-static-aliyun-doc.aliyuncs.com/file-manage-files/zh-CN/20250925/wpimhv/rap.png",
            config=config
        )

        print(f"✅ 任务创建成功: {result.task_id}")

        # 等待完成
        print("⏳ 等待视频生成...")
        final_result = client.wait_for_completion(
            result.task_id,
            check_interval=15,
            max_wait_time=600
        )

        print(f"🎉 视频生成成功！")
        print(f"📹 视频URL: {final_result.video_url}")
        print(f"📊 元数据: {final_result.metadata}")

    except Exception as e:
        print(f"❌ 错误: {e}")


if __name__ == "__main__":
    example_usage()
