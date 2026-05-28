"""
Crystal Ball — 全局配置

通过环境变量或 .env 文件加载，使用 pydantic-settings 校验。
"""

import os
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(__file__), "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── LLM ──────────────────────────────────────
    llm_api_key: str = Field(..., description="LLM API Key")
    llm_base_url: str = Field(
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="OpenAI-compatible base URL",
    )
    llm_model_name: str = Field("qwen-plus", description="Model name")

    # ── 服务 ─────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True

    # ── 文件上传 ─────────────────────────────────
    max_upload_mb: int = 50
    upload_dir: str = Field(
        default_factory=lambda: os.path.join(os.path.dirname(__file__), "uploads"),
    )

    # ── 仿真 ─────────────────────────────────────
    default_max_rounds: int = 10


settings = Settings()


def update_settings(updates: dict):
    """运行时动态更新配置"""
    for key, value in updates.items():
        if hasattr(settings, key):
            object.__setattr__(settings, key, value)
