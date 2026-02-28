"""Storyboard designer module for creating shot-by-shot sequences."""

import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.config import get_settings
from src.generators.llm_client import UnifiedLLMClient, LLMError
from src.models import Shot, ShotType, Storyboard, SubtitleStyle, Transition, TransitionType
from src.utils.json_parser import parse_llm_json

logger = logging.getLogger(__name__)


def clean_storyboard_data(data: dict) -> dict:
    """清理storyboard数据，修正无效的枚举值.

    Args:
        data: 原始storyboard数据

    Returns:
        清理后的数据
    """
    if "shots" not in data:
        return data

    for shot in data["shots"]:
        # 修正shot_type
        if "shot_type" in shot:
            shot_type = shot["shot_type"]
            if shot_type == "text":
                shot["shot_type"] = "text_overlay"
            elif shot_type not in ["scene", "close_up", "medium_shot", "wide_shot", "graphic", "text_overlay"]:
                shot["shot_type"] = "medium_shot"

        # 修正transition.type
        if "transition" in shot and isinstance(shot["transition"], dict):
            trans_type = shot["transition"].get("type", "cut")
            if trans_type == "none" or trans_type not in ["cut", "fade", "dissolve", "slide", "zoom"]:
                shot["transition"]["type"] = "cut"

    return data


class StoryboardError(Exception):
    """Storyboard generation error."""

    pass


class StoryboardDesigner:
    """分镜头设计器 - 将文案拆分为抖音风格的快节奏镜头."""

    def __init__(self, api_key: Optional[str] = None, cache_enabled: Optional[bool] = None):
        """初始化分镜头设计器.

        Args:
            api_key: API密钥，默认从配置读取
            cache_enabled: 是否启用缓存，默认从配置读取
        """
        settings = get_settings()

        self.cache_enabled = cache_enabled if cache_enabled is not None else settings.cache.enabled
        self.cache_dir = Path(settings.cache.storyboards_dir)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        # 使用统一的LLM客户端
        self.llm_client = UnifiedLLMClient(api_key=api_key)

        # 抖音镜头规则
        self.shot_rules = settings.douyin.shot_rules

    def _get_cache_key(self, script_id: str, aspect_ratio: str) -> str:
        """生成缓存键."""
        content = f"{script_id}_{aspect_ratio}"
        return hashlib.md5(content.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> Optional[dict[str, Any]]:
        """从缓存加载分镜头."""
        if not self.cache_enabled:
            return None

        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"缓存读取失败: {e}")
        return None

    def _save_to_cache(self, cache_key: str, result: dict[str, Any]) -> None:
        """保存分镜头到缓存."""
        if not self.cache_enabled:
            return

        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"缓存保存失败: {e}")

    def _load_prompt_template(self) -> str:
        """加载提示词模板."""
        # 优先使用v2版本（支持双提示词：visual_prompt和video_prompt）
        prompt_file_v2 = Path(__file__).parent.parent.parent / "prompts" / "storyboard_douyin_v2.txt"
        prompt_file_v1 = Path(__file__).parent.parent.parent / "prompts" / "storyboard_douyin.txt"

        # 检查v2是否存在
        if prompt_file_v2.exists():
            logger.info("使用 v2 提示词模板（支持双提示词）")
            prompt_file = prompt_file_v2
        else:
            logger.info("使用 v1 提示词模板")
            prompt_file = prompt_file_v1

        if not prompt_file.exists():
            raise StoryboardError(f"提示词模板不存在: {prompt_file}")

        with open(prompt_file, encoding="utf-8") as f:
            template = f.read()
            logger.info(f"提示词模板加载成功，长度: {len(template)} 字符")
            return template

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((StoryboardError, Exception)),
    )
    def _call_llm(self, prompt: str) -> str:
        """调用LLM生成分镜头."""
        try:
            logger.info(f"调用LLM，提示词长度: {len(prompt)} 字符")
            response = self.llm_client.call(prompt)
            logger.info(f"LLM返回，响应长度: {len(response)} 字符")
            return response
        except LLMError as e:
            logger.error(f"LLM调用失败: {e}")
            raise StoryboardError(f"LLM调用失败: {e}")

    def _parse_llm_response(self, response: str) -> dict[str, Any]:
        """解析LLM响应为结构化数据."""
        try:
            return parse_llm_json(response)
        except ValueError as e:
            raise StoryboardError(f"LLM返回的不是有效的JSON格式: {e}")

    def _parse_shots(self, shots_data: list[dict]) -> list[Shot]:
        """解析镜头数据."""
        shots = []
        logger.info(f"开始解析 {len(shots_data)} 个镜头数据")

        for i, item in enumerate(shots_data):
            try:
                # 获取shot_id（兼容数字和字符串）
                shot_id_raw = item.get("shot_id") or item.get("id") or f"shot_{i+1:03d}"
                shot_id = str(shot_id_raw)

                # 获取sequence（兼容数字，如果没有则用索引）
                sequence = item.get("sequence") or i + 1

                # 获取visual_prompt（兼容不同字段名）
                visual_prompt = item.get("visual_prompt") or item.get("scene_desc") or item.get("description", "")
                if not visual_prompt:
                    logger.warning(f"镜头 {i} ({shot_id}): 缺少 visual_prompt 字段")
                    continue

                # 获取video_prompt（可选，用于视频生成）
                video_prompt = item.get("video_prompt", "")  # 新增字段

                # 获取duration（兼容 "3s" 和 3.0 格式）
                duration_raw = item.get("duration") or 3.0
                if isinstance(duration_raw, str):
                    # 移除 's' 后缀并转换
                    duration_raw = duration_raw.replace("s", "").replace("秒", "").strip()
                    duration = float(duration_raw) if duration_raw else 3.0
                else:
                    duration = float(duration_raw)

                # 解析shot_type（兼容多种格式）
                shot_type_raw = item.get("shot_type") or "medium_shot"
                # 标准化shot_type名称
                shot_type_mapping = {
                    "wide shot": "wide_shot",
                    "close-up": "close_up",
                    "close up": "close_up",
                    "medium shot": "medium_shot",
                    "graphic": "graphic",
                    "text": "text_overlay",
                    "scene": "scene",
                }
                shot_type_str = shot_type_mapping.get(shot_type_raw.lower(), shot_type_raw)
                if shot_type_str == "text":
                    shot_type_str = "text_overlay"
                elif shot_type_str not in ["scene", "close_up", "medium_shot", "wide_shot", "graphic", "text_overlay"]:
                    shot_type_str = "medium_shot"

                # 解析转场（可能缺失）
                transition_data = item.get("transition", {"type": "cut", "duration": 0.3})
                if isinstance(transition_data, str):
                    transition_data = {"type": "cut", "duration": 0.3}

                transition_type_str = transition_data.get("type", "cut")
                if transition_type_str == "none" or transition_type_str not in ["cut", "fade", "dissolve", "slide", "zoom"]:
                    transition_type_str = "cut"

                transition = Transition(
                    type=TransitionType(transition_type_str),
                    duration=float(transition_data.get("duration", 0.3)),
                    direction=transition_data.get("direction"),
                )

                # 解析字幕
                subtitle = None
                if "subtitle" in item and isinstance(item["subtitle"], dict):
                    from src.models import SubtitleStyle
                    sub_data = item["subtitle"]
                    subtitle = SubtitleStyle(
                        text=sub_data.get("text", ""),
                        style=sub_data.get("style", "normal"),
                        animation=sub_data.get("animation"),
                    )

                # 获取audio_text（兼容不同字段名）
                audio_text = item.get("audio_text") or item.get("audio") or item.get("narration", "")

                shot = Shot(
                    shot_id=shot_id,
                    sequence=int(sequence),
                    visual_prompt=visual_prompt,
                    video_prompt=video_prompt if video_prompt else None,  # 新增字段
                    audio_text=audio_text,
                    duration=duration,
                    shot_type=ShotType(shot_type_str),
                    camera=item.get("camera", "eye_level"),
                    transition=transition,
                    style_tags=item.get("style_tags", ["抖音风", "快节奏"]),
                    subtitle=subtitle,
                )
                shots.append(shot)
                logger.debug(f"镜头 {i+1} 解析成功: {shot.shot_id}, video_prompt={bool(shot.video_prompt)}")
            except Exception as e:
                logger.warning(f"镜头 {i}: 解析失败 {e}")
                logger.debug(f"镜头数据: {item}")

        logger.info(f"成功解析 {len(shots)}/{len(shots_data)} 个镜头")
        return shots

    def _calculate_expected_shot_count(self, total_duration: float) -> tuple[int, int]:
        """计算预期镜头数量范围.

        Args:
            total_duration: 总时长(秒)

        Returns:
            (最小镜头数, 最大镜头数)
        """
        min_shot_duration = self.shot_rules["max_duration"]  # 5秒
        max_shot_duration = self.shot_rules["min_duration"]  # 2秒

        min_shots = int(total_duration / min_shot_duration)
        max_shots = int(total_duration / max_shot_duration)

        return min_shots, max_shots

    def _validate_storyboard(self, storyboard: dict) -> bool:
        """验证分镜头数据."""
        # 检查必要字段
        required_fields = ["storyboard_id", "script_id", "total_shots", "shots", "total_duration"]
        for field in required_fields:
            if field not in storyboard:
                logger.warning(f"分镜头缺少字段: {field}")
                return False

        # 检查镜头数量
        shots = storyboard.get("shots", [])
        if len(shots) == 0:
            logger.warning("分镜头没有镜头数据")
            return False

        # 检查时长合理性
        total_duration = storyboard["total_duration"]
        min_shots, max_shots = self._calculate_expected_shot_count(total_duration)

        if len(shots) < min_shots or len(shots) > max_shots:
            logger.warning(
                f"镜头数量不合理: {len(shots)} (预期: {min_shots}-{max_shots})"
            )

        return True

    def design(
        self,
        script: Any,
        aspect_ratio: str = "9:16",
        use_cache: bool = True,
        feedback: Optional[str] = None,
    ) -> Storyboard:
        """设计分镜头.

        Args:
            script: 文案对象 (DouyinScript)
            aspect_ratio: 画面比例 (默认9:16抖音竖屏)
            use_cache: 是否使用缓存
            feedback: 改进建议（用于重试场景）

        Returns:
            分镜头对象
        """
        script_id = script.script_id
        total_duration = script.total_duration

        logger.info(f"设计分镜头: {script_id}, 时长: {total_duration}秒, 比例: {aspect_ratio}")
        if feedback:
            logger.info(f"包含改进建议: {len(feedback)} 字符")

        # 检查缓存（如果有feedback则不使用缓存）
        if use_cache and not feedback:
            cache_key = self._get_cache_key(script_id, aspect_ratio)
            cached = self._load_from_cache(cache_key)
            if cached and self._validate_storyboard(cached):
                logger.info("从缓存加载分镜头")
                return self._parse_storyboard_from_dict(cached, script_id=script_id)

        # 加载提示词模板
        template = self._load_prompt_template()

        # 构建文案信息
        script_info = {
            "script_id": script_id,
            "title": script.title,
            "total_duration": total_duration,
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
        }

        # 构建提示词
        script_json = json.dumps(script_info, ensure_ascii=False, indent=2)

        # 如果有改进建议，添加到提示词中
        feedback_section = ""
        if feedback:
            feedback_section = f"""

## 改进建议

请参考以下改进建议重新设计分镜头，确保解决指出的问题：

{feedback}

"""

        prompt = template.format(
            script_info=script_json,
            script_id=script_id,
        )
        prompt = prompt.replace("{feedback_section}", feedback_section.strip())

        # 调用LLM
        logger.info("调用LLM设计分镜头...")
        response = self._call_llm(prompt)

        # 调试：打印LLM响应的前500字符
        logger.info(f"LLM响应长度: {len(response)} 字符")
        logger.info(f"LLM响应前500字符: {response[:500]}")

        # 解析响应
        result = self._parse_llm_response(response)

        # 调试：打印解析后的JSON结构
        logger.info(f"解析后的JSON键: {list(result.keys())}")

        # 兼容不同的字段名：shots 或 shot_list
        shots_data = result.get("shots", []) or result.get("shot_list", [])
        logger.info(f"LLM返回了 {len(shots_data)} 个镜头")

        # 如果没有shots，打印整个result（前1000字符）
        if len(shots_data) == 0:
            logger.warning(f"没有找到shots字段，完整结果: {str(result)[:1000]}")

        # 验证结果
        if not self._validate_storyboard(result):
            logger.warning("分镜头验证失败，但继续使用")

        # 构建分镜头对象（传入script_id以防LLM返回中缺少）
        storyboard = self._parse_storyboard_from_dict(result, script_id=script_id)

        # 检查是否有有效的镜头
        if storyboard.total_shots == 0:
            raise StoryboardError("分镜头解析失败：没有生成任何有效镜头。请检查LLM返回的JSON格式。")

        # 保存到缓存（仅当没有feedback时）
        if use_cache and not feedback:
            cache_key = self._get_cache_key(script_id, aspect_ratio)
            self._save_to_cache(cache_key, result)

        logger.info(
            f"分镜头设计完成: {storyboard.total_shots}个镜头, "
            f"平均{storyboard.total_duration / storyboard.total_shots:.1f}秒/镜头"
        )

        return storyboard

    def _parse_storyboard_from_dict(self, data: dict, script_id: Optional[str] = None) -> Storyboard:
        """从字典构建分镜头对象.

        Args:
            data: LLM返回的数据
            script_id: 文案ID（可选，如果data中没有script_id则使用此值）
        """
        # 解析镜头（兼容 shots 和 shot_list 字段）
        shots_data = data.get("shots", []) or data.get("shot_list", [])
        shots = self._parse_shots(shots_data)

        # 计算实际总时长
        total_duration = sum(shot.duration for shot in shots)

        # 构建元数据
        metadata = data.get("metadata", {})
        metadata["shot_pacing"] = "fast"
        metadata["average_shot_duration"] = total_duration / len(shots) if shots else 0

        # 获取script_id（优先使用data中的，否则使用传入的参数）
        final_script_id = data.get("script_id", script_id)
        if not final_script_id:
            final_script_id = f"script_{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 构建分镜头对象
        storyboard = Storyboard(
            storyboard_id=data.get(
                "storyboard_id",
                f"storyboard_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            ),
            script_id=final_script_id,
            total_shots=len(shots),
            aspect_ratio=data.get("aspect_ratio", "9:16"),
            shots=shots,
            total_duration=total_duration,
            metadata=metadata,
        )

        return storyboard

    def design_from_sections(
        self,
        sections: list,
        script_id: str,
        aspect_ratio: str = "9:16",
    ) -> Storyboard:
        """直接从段落列表设计分镜头 (简化版本).

        Args:
            sections: 段落列表
            script_id: 文案ID
            aspect_ratio: 画面比例

        Returns:
            分镜头对象
        """
        logger.info(f"从段落设计分镜头: {len(sections)}个段落")

        shots = []
        sequence = 1

        for section in sections:
            # 根据段落时长计算镜头数
            section_duration = section.get("duration", 3.0)
            num_shots = max(1, int(section_duration / self.shot_rules["optimal_duration"]))

            # 平均分配时长
            shot_duration = section_duration / num_shots

            for i in range(num_shots):
                shot = Shot(
                    shot_id=f"shot_{sequence:03d}",
                    sequence=sequence,
                    visual_prompt=self._generate_visual_prompt(section, i, num_shots),
                    audio_text=section.get("content", "")[
                        :100 :  # 截取部分文字作为配音
                    ],
                    duration=shot_duration,
                    shot_type=self._select_shot_type(section),
                    camera="eye_level",
                    transition=Transition(
                        type=TransitionType.CUT,
                        duration=0.2,
                    ),
                    style_tags=["抖音风", "快节奏"],
                    subtitle={
                        "text": section.get("content", "")[:30],
                        "style": section.get("subtitle_style", "normal"),
                    },
                )
                shots.append(shot)
                sequence += 1

        total_duration = sum(shot.duration for shot in shots)

        storyboard = Storyboard(
            storyboard_id=f"storyboard_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            script_id=script_id,
            total_shots=len(shots),
            aspect_ratio=aspect_ratio,
            shots=shots,
            total_duration=total_duration,
            metadata={
                "shot_pacing": "fast",
                "average_shot_duration": total_duration / len(shots) if shots else 0,
            },
        )

        logger.info(f"分镜头设计完成: {len(shots)}个镜头")
        return storyboard

    def _generate_visual_prompt(self, section: dict, shot_index: int, total_shots: int) -> str:
        """生成画面描述."""
        base_prompt = "竖屏构图，抖音风格，高饱和度，快节奏，居中构图，上下留白放字幕"

        section_type = section.get("type", "normal")

        if section_type == "hook":
            return f"{base_prompt}，人物特写，抓眼球，悬念感，高对比度"
        elif section_type == "pain_point":
            return f"{base_prompt}，真实场景，贴近生活，共鸣感"
        elif section_type == "concept":
            return f"{base_prompt}，图解动画，清晰易懂，可视化，色彩鲜明"
        elif section_type == "example":
            return f"{base_prompt}，场景演示，具体生动，生活化"
        elif section_type == "summary":
            return f"{base_prompt}，温暖积极，正能量，升华感"
        elif section_type == "cta":
            return f"{base_prompt}，引导互动，友好期待，动作提示"
        else:
            return base_prompt

    def _select_shot_type(self, section: dict) -> ShotType:
        """选择镜头类型."""
        section_type = section.get("type", "normal")

        if section_type in ["hook", "cta", "summary"]:
            return ShotType.CLOSE_UP
        elif section_type == "concept":
            return ShotType.GRAPHIC
        elif section_type == "example":
            return ShotType.SCENE
        else:
            return ShotType.MEDIUM
