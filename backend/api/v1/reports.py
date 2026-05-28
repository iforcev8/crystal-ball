"""
Crystal Ball — 报告 API
"""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from ...core.report.pipeline import ReportPipeline
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.api.reports")
reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/generate", methods=["POST"])
def generate_report():
    """
    生成分析报告

    请求体:
    {
        "graph_id": "cb_xxxx",
        "run_id": "run_xxxx",       // 可选
        "run_result": {...},         // 或直接传入结果
        "requirement": "分析消费者行为趋势"
    }
    """
    data = request.get_json() or {}
    graph_id = data.get("graph_id")
    if not graph_id:
        return jsonify({"success": False, "error": "请提供 graph_id"}), 400

    run_result = data.get("run_result", {})
    requirement = data.get("requirement", "")

    try:
        from .datasources import _get_graph_provider
        provider = _get_graph_provider()
        pipeline = ReportPipeline(provider)
        report = pipeline.generate(
            graph_id=graph_id,
            run_result=run_result,
            requirement=requirement,
        )
        return jsonify({"success": True, "data": report})
    except Exception as e:
        logger.error(f"报告生成失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
