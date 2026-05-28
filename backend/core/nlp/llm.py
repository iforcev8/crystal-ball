"""
Crystal Ball — LLM 客户端

统一封装 OpenAI-compatible API 调用，支持文本生成和结构化输出。
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

import httpx
import yaml
from openai import OpenAI

from ...settings import settings
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.llm")


class LLMClient:
    """轻量级 OpenAI-compatible LLM 客户端"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        # 使用不验证 SSL 的 httpx 客户端，兼容企业网络代理环境
        http_client = httpx.Client(verify=False)
        self._client = OpenAI(
            api_key=api_key or settings.llm_api_key,
            base_url=base_url or settings.llm_base_url,
            http_client=http_client,
        )
        self.model = model or settings.llm_model_name

    # ── 基础调用 ──────────────────────────────────

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens

        resp = self._client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages, **kwargs)

    # ── 结构化输出 ─────────────────────────────────

    def generate_json(
        self,
        prompt: str,
        system: str = "",
        temperature: float = 0.3,
    ) -> Any:
        if not system:
            system = "你是一个数据处理助手，请严格按照 JSON 格式返回结果。不要添加任何 markdown 标记。"

        raw = self.generate(prompt, system=system, temperature=temperature)
        return self._parse_json(raw)

    def generate_yaml(
        self,
        prompt: str,
        system: str = "",
        temperature: float = 0.3,
    ) -> Any:
        """让 LLM 返回 YAML 格式结果，解析后返回 Python 对象"""
        if not system:
            system = "你是一个数据分析助手。请严格按照 YAML 格式返回结果，不要添加任何 markdown 标记或额外说明。"

        raw = self.generate(prompt, system=system, temperature=temperature)
        return self._parse_yaml(raw)

    @staticmethod
    def _parse_yaml(text: str) -> Any:
        text = text.strip()
        md = re.search(r"```(?:ya?ml)?\s*\n?(.*?)```", text, re.DOTALL)
        if md:
            text = md.group(1).strip()
        return yaml.safe_load(text)

    @staticmethod
    def _parse_json(text: str) -> Any:
        text = text.strip()
        # 去掉 markdown 代码块
        md = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
        if md:
            text = md.group(1).strip()
        return json.loads(text)
