"""Hashtag generator for Douyin videos."""

import hashlib
import json
import logging
from pathlib import Path
from typing import Any

from dashscope import Generation

from src.config import get_settings

logger = logging.getLogger(__name__)


class HashtagGenerator:
    """话题标签生成器 - 生成抖音风格的话题标签."""

    def __init__(self, cache_enabled: bool = True):
        """初始化话题标签生成器.

        Args:
            cache_enabled: 是否启用缓存
        """
        self.settings = get_settings()
        self.cache_enabled = cache_enabled
        self.cache_dir = Path(self.settings.cache.analysis_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        title: str,
        content: str,
        category: str = "教育",
        count: int = 5,
        use_cache: bool = True,
    ) -> list[str]:
        """生成话题标签.

        Args:
            title: 视频标题
            content: 视频内容摘要
            category: 内容分类
            count: 生成数量
            use_cache: 是否使用缓存

        Returns:
            话题标签列表 (带#前缀)
        """
        cache_key = self._get_cache_key(title, content, category, count)

        if use_cache and self.cache_enabled:
            cached = self._load_from_cache(cache_key)
            if cached:
                logger.info(f"话题标签缓存命中: {cache_key}")
                return cached

        # 生成标签
        tags = self._generate_tags(title, content, category, count)

        # 保存缓存
        if self.cache_enabled:
            self._save_to_cache(cache_key, tags)

        return tags

    def _get_cache_key(self, title: str, content: str, category: str, count: int) -> str:
        """生成缓存键."""
        content_str = f"{title}|{content}|{category}|{count}"
        return hashlib.md5(content_str.encode()).hexdigest()

    def _load_from_cache(self, cache_key: str) -> list[str] | None:
        """从缓存加载."""
        cache_file = self.cache_dir / f"hashtags_{cache_key}.json"

        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data.get("tags", [])
            except Exception as e:
                logger.warning(f"加载缓存失败: {e}")

        return None

    def _save_to_cache(self, cache_key: str, tags: list[str]) -> None:
        """保存到缓存."""
        cache_file = self.cache_dir / f"hashtags_{cache_key}.json"

        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump({"tags": tags}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"保存缓存失败: {e}")

    def _generate_tags(
        self, title: str, content: str, category: str, count: int
    ) -> list[str]:
        """调用LLM生成话题标签."""
        prompt = self._build_prompt(title, content, category, count)

        try:
            response = Generation.call(
                model=self.settings.bailian.llm_model,
                prompt=prompt,
                max_tokens=500,
                temperature=0.7,
                api_key=self.settings.bailian.api_key,
            )

            if response.status_code == 200:
                result_text = response.output.text
                tags = self._parse_tags(result_text)
                return tags[:count]
            else:
                logger.error(f"LLM调用失败: {response.message}")
                return self._get_default_tags(category, count)

        except Exception as e:
            logger.error(f"生成话题标签失败: {e}")
            return self._get_default_tags(category, count)

    def _build_prompt(
        self, title: str, content: str, category: str, count: int
    ) -> str:
        """构建提示词."""
        return f"""你是一位抖音话题标签专家。请为以下抖音视频生成{count}个高质量的话题标签。

【视频标题】
{title}

【内容摘要】
{content}

【内容分类】
{category}

【抖音话题标签特点】
1. 热门度高，容易上推荐
2. 与内容高度相关
3. 用词简洁，2-4个字
4. 包含领域关键词和情感词
5. 符合年轻用户语言习惯

【生成规则】
- 只返回标签列表，每行一个
- 标签格式：#标签名（不要有多余文字）
- 优先使用领域通用标签
- 加入1-2个情感/情绪类标签
- 考虑当前抖音热门趋势

【示例】
#心理学
#认知科学
#自我提升
#知识科普
#大学生

请为这个视频生成{count}个话题标签："""

    def _parse_tags(self, text: str) -> list[str]:
        """解析标签."""
        tags = []
        lines = text.strip().split("\n")

        for line in lines:
            line = line.strip()
            if line and line.startswith("#"):
                tag = line.split()[0]  # 只取#开头的标签
                tags.append(tag)

        return tags

    def _get_default_tags(self, category: str, count: int) -> list[str]:
        """获取默认标签."""
        default_tags_map = {
            "教育": ["#知识科普", "#学习", "#教育", "#自我提升", "#干货分享"],
            "心理": ["#心理学", "#心理健康", "#情绪管理", "#自我认知", "#治愈"],
            "认知": ["#认知科学", "#脑科学", "#思维方式", "#认知提升", "#科学普及"],
            "经济": ["#经济学", "#财经", "#理财", "#商业思维", "#经济学科普"],
            "社会": ["#社会学", "#社会观察", "#人文", "#社会科学", "#社会现象"],
        }

        # 根据分类获取标签
        tags = []
        for key in default_tags_map:
            if key in category:
                tags = default_tags_map[key]
                break

        # 如果没有匹配，使用通用教育标签
        if not tags:
            tags = default_tags_map["教育"]

        return tags[:count]

    def get_trending_tags(self, category: str = "教育", limit: int = 10) -> list[str]:
        """获取热门话题标签（模拟数据）.

        Args:
            category: 内容分类
            limit: 返回数量

        Returns:
            热门标签列表
        """
        # 真实场景应该调用抖音API或爬取热点数据
        trending_map = {
            "教育": [
                "#知识科普",
                "#学习方法",
                "#自我提升",
                "#大学生",
                "#考研",
                "#职场",
                "#技能提升",
                "#干货",
                "#教育",
                "#认知升级",
            ],
            "心理": [
                "#心理健康",
                "#情绪管理",
                "#治愈",
                "#心理学",
                "#情感",
                "#人际关系",
                "#焦虑",
                "#自我成长",
                "#MBTI",
                "#心理测试",
            ],
            "认知": [
                "#认知科学",
                "#脑科学",
                "#思维方式",
                "#逻辑思维",
                "#批判性思维",
                "#认知偏差",
                "#决策",
                "#学习",
                "#记忆",
                "#注意力",
            ],
        }

        tags = trending_map.get(category, trending_map["教育"])
        return tags[:limit]


__all__ = ["HashtagGenerator"]
