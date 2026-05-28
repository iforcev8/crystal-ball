"""
Crystal Ball — 配置中心 API

支持前端页面动态修改 LLM 配置和系统设置。
"""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from ...settings import settings, update_settings
from ...core.nlp.llm import LLMClient
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.api.config")
config_bp = Blueprint("config", __name__)


@config_bp.route("/", methods=["GET"])
def get_config():
    """获取当前配置（脱敏）"""
    return jsonify({
        "success": True,
        "data": {
            "llm": {
                "base_url": settings.llm_base_url,
                "model_name": settings.llm_model_name,
                "api_key_set": bool(settings.llm_api_key and settings.llm_api_key != "your-api-key"),
            },
            "simulation": {
                "default_max_rounds": settings.default_max_rounds,
            },
            "upload": {
                "max_upload_mb": settings.max_upload_mb,
            },
        },
    })


@config_bp.route("/llm", methods=["PUT"])
def update_llm_config():
    """
    更新 LLM 配置

    请求体:
    {
        "api_key": "sk-xxx",        // 可选
        "base_url": "https://...",  // 可选
        "model_name": "gpt-4"      // 可选
    }
    """
    data = request.get_json() or {}

    updates = {}
    if "api_key" in data and data["api_key"]:
        updates["llm_api_key"] = data["api_key"]
    if "base_url" in data and data["base_url"]:
        updates["llm_base_url"] = data["base_url"]
    if "model_name" in data and data["model_name"]:
        updates["llm_model_name"] = data["model_name"]

    if not updates:
        return jsonify({"success": False, "error": "没有有效的配置项"}), 400

    update_settings(updates)
    logger.info(f"LLM 配置已更新: {list(updates.keys())}")

    return jsonify({
        "success": True,
        "data": {
            "base_url": settings.llm_base_url,
            "model_name": settings.llm_model_name,
            "api_key_set": bool(settings.llm_api_key and settings.llm_api_key != "your-api-key"),
        },
    })


@config_bp.route("/llm/test", methods=["POST"])
def test_llm_connection():
    """
    测试 LLM 连接是否正常

    请求体（可选，使用临时配置测试）:
    {
        "api_key": "sk-xxx",
        "base_url": "https://...",
        "model_name": "gpt-4"
    }
    """
    data = request.get_json() or {}

    api_key = data.get("api_key") or settings.llm_api_key
    base_url = data.get("base_url") or settings.llm_base_url
    model_name = data.get("model_name") or settings.llm_model_name

    try:
        client = LLMClient(api_key=api_key, base_url=base_url, model=model_name)
        response = client.generate("请回复'连接成功'四个字。", temperature=0)
        return jsonify({
            "success": True,
            "data": {
                "response": response[:100],
                "model": model_name,
            },
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"连接失败: {str(e)}",
        }), 400


@config_bp.route("/simulation", methods=["PUT"])
def update_simulation_config():
    """
    更新仿真配置

    请求体:
    {
        "default_max_rounds": 10
    }
    """
    data = request.get_json() or {}
    updates = {}

    if "default_max_rounds" in data:
        val = int(data["default_max_rounds"])
        if val < 1 or val > 100:
            return jsonify({"success": False, "error": "轮次范围 1-100"}), 400
        updates["default_max_rounds"] = val

    if updates:
        update_settings(updates)

    return jsonify({"success": True, "data": updates})
