"""
Crystal Ball — 文本处理

文档切块、格式解析。
"""

from __future__ import annotations

import re
from typing import List


def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
) -> List[str]:
    """将长文本切分为重叠片段"""
    if len(text) <= chunk_size:
        return [text]

    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap
    return chunks


def extract_text_from_md(content: str) -> str:
    """清理 Markdown 文本，保留可读内容"""
    content = re.sub(r"!\[.*?\]\(.*?\)", "", content)  # 图片
    content = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", content)  # 链接
    content = re.sub(r"```.*?```", "", content, flags=re.DOTALL)  # 代码块
    content = re.sub(r"`[^`]+`", "", content)  # 内联代码
    content = re.sub(r"#+\s*", "", content)  # 标题标记
    content = re.sub(r"\n{3,}", "\n\n", content)  # 多余空行
    return content.strip()
