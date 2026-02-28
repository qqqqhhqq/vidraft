"""JSON parsing utilities for handling LLM responses."""

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


def parse_llm_json(response: str) -> dict[str, Any]:
    """解析LLM返回的JSON，处理各种格式问题.

    Args:
        response: LLM返回的文本

    Returns:
        解析后的字典

    Raises:
        ValueError: 如果无法解析JSON
    """
    # 提取JSON部分
    json_str = extract_json(response)

    # 尝试直接解析
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.debug(f"直接解析失败: {e}，尝试清理格式")

    # 清理JSON字符串
    cleaned = clean_json_string(json_str)

    # 尝试解析清理后的JSON
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.debug(f"清理后解析失败: {e}，尝试修复JSON")

    # 尝试修复JSON
    fixed = fix_json_string(cleaned)

    try:
        return json.loads(fixed)
    except json.JSONDecodeError as e:
        logger.error(f"所有方法都失败了: {e}")
        logger.error(f"清理后的JSON: {cleaned[:500]}")
        raise ValueError(f"无法解析LLM返回的JSON: {e}")


def extract_json(response: str) -> str:
    """从响应中提取JSON部分.

    Args:
        response: 完整响应

    Returns:
        JSON字符串
    """
    response = response.strip()

    # 查找JSON代码块
    if "```json" in response:
        start = response.find("```json") + 7
        end = response.find("```", start)
        return response[start:end].strip()
    elif "```" in response:
        start = response.find("```") + 3
        end = response.find("```", start)
        return response[start:end].strip()

    # 尝试找到第一个{和最后一个}
    first_brace = response.find("{")
    last_brace = response.rfind("}")

    if first_brace != -1 and last_brace != -1:
        return response[first_brace:last_brace + 1]

    return response


def clean_json_string(json_str: str) -> str:
    """清理JSON字符串.

    Args:
        json_str: 原始JSON字符串

    Returns:
        清理后的JSON字符串
    """
    # 移除注释（如果有的话）
    json_str = re.sub(r'//.*?\n', '\n', json_str)
    json_str = re.sub(r'/\*.*?\*/', '', json_str, flags=re.DOTALL)

    # 处理字符串值中的换行符
    # 在JSON字符串值中，换行符应该被转义为\n
    def replace_newlines_in_strings(match):
        """替换字符串值中的换行符."""
        # match.group(0) 是整个匹配，包括引号
        # match.group(1) 是引号内的内容
        content = match.group(1)
        # 转义换行符和其他特殊字符
        content = content.replace('\n', '\\n')
        content = content.replace('\r', '\\r')
        content = content.replace('\t', '\\t')
        # 移除多余的空格
        content = ' '.join(content.split())
        return f'"{content}"'

    # 匹配引号包围的字符串（使用非贪婪匹配）
    # 注意：这个正则不会处理转义的引号，但对于大多数情况足够了
    json_str = re.sub(r'"([^"]*)"', replace_newlines_in_strings, json_str)

    # 移除不在字符串中的换行符
    lines = []
    in_string = False
    escape = False

    for char in json_str:
        if char == '"' and not escape:
            in_string = not in_string
        elif char == '\\' and in_string:
            escape = not escape
            lines.append(char)
            continue

        if not in_string and char in '\n\r':
            # 不在字符串中，移除换行符
            if char == '\n' and lines and lines[-1] not in ' \t[{(:,':
                # 在需要的地方添加空格
                lines.append(' ')
        else:
            lines.append(char)

        escape = False

    return ''.join(lines)


def fix_json_string(json_str: str) -> str:
    """尝试修复常见的JSON格式问题.

    Args:
        json_str: 清理后的JSON字符串

    Returns:
        修复后的JSON字符串
    """
    # 移除所有换行和多余的空格
    json_str = re.sub(r'\s+', ' ', json_str)

    # 修复缺失的逗号
    # 在 } 后跟 " 之前添加逗号
    json_str = re.sub(r'}\s*"', '}, "', json_str)
    # 在 ] 后跟 " 之前添加逗号
    json_str = re.sub(r']\s*"', '], "', json_str)
    # 在 ] 后跟 } 之前添加逗号
    json_str = re.sub(r']\s*}', '], }', json_str)
    # 在 "true" / "false" / "null" 后跟 } 之前添加逗号
    json_str = re.sub(r'(true|false|null)\s*}', r'\1, }', json_str)
    # 在数字后跟 " 之前添加逗号
    json_str = re.sub(r'(\d)\s*"', r'\1, "', json_str)
    # 在数字后跟 { 之前添加逗号
    json_str = re.sub(r'(\d)\s*{', r'\1, {', json_str)

    return json_str


__all__ = ["parse_llm_json"]
