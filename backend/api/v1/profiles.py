"""
Crystal Ball — Business Profile API

从已上传的数据生成业务画像和因子列表。
"""

from __future__ import annotations

import os

from flask import Blueprint, jsonify, request

from ...core.data.table_parser import get_rows
from ...core.profile.data_profiler import build_data_profile
from ...core.profile.factor_extractor import extract_factors, build_business_profile
from ...settings import settings
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.api.profiles")
profiles_bp = Blueprint("profiles", __name__)

UPLOAD_DIR = os.path.join(settings.upload_dir, "tables")
DOCS_DIR = os.path.join(settings.upload_dir, "docs")


def _find_file(file_id: str) -> str | None:
    """根据 file_id 查找上传的文件（表格或文档）"""
    # 表格文件
    if os.path.isdir(UPLOAD_DIR):
        for fname in os.listdir(UPLOAD_DIR):
            if fname.startswith(file_id):
                return os.path.join(UPLOAD_DIR, fname)
    # 文档文件
    if os.path.isdir(DOCS_DIR):
        for fname in os.listdir(DOCS_DIR):
            if fname.startswith(file_id):
                return os.path.join(DOCS_DIR, fname)
    return None


@profiles_bp.route("/generate", methods=["POST"])
def generate_profile():
    """
    生成 Business Profile + 因子列表。

    请求体:
    {
        "file_id": "tbl_xxx",           // 必填：已上传文件的 ID
        "doc_context": "...",           // 可选：补充文档文本
        "max_rows": 5000               // 可选：分析最大行数
    }

    返回:
    {
        "success": true,
        "data": {
            "business_summary": "...",
            "domain": "电商",
            "data_profile": { ... },
            "kpi_columns": ["gmv", "units"],
            "factors": [ ... ],
            "summary_text": "..."
        }
    }
    """
    data = request.get_json() or {}
    file_id = data.get("file_id")

    if not file_id:
        return jsonify({"success": False, "error": "请提供 file_id"}), 400

    file_path = _find_file(file_id)
    if not file_path:
        return jsonify({"success": False, "error": "文件不存在"}), 404

    try:
        # 判断是文档还是表格
        ext = os.path.splitext(file_path)[1].lower()
        is_doc = ext in (".md", ".txt", ".pdf")

        if is_doc:
            # 文档文件：提取文本，直接走 LLM 生成业务画像
            from ..v1.datasources import _extract_text
            text = _extract_text(file_path, ext)
            if not text.strip():
                return jsonify({"success": False, "error": "文档内容为空"}), 400

            # 用文档内容作为 doc_context 生成因子
            doc_context = data.get("doc_context", "")
            full_context = f"{text}\n\n{doc_context}" if doc_context else text

            # 构造一个最小化的 data_profile 供因子提取用
            from ...core.profile.data_profiler import DataProfile
            profile_obj = DataProfile(
                filename=os.path.basename(file_path),
                row_count=0,
                col_count=0,
                columns=[],
            )
            factor_result = extract_factors(profile_obj, doc_context=full_context)
            biz_profile = build_business_profile(profile_obj, factor_result)
            biz_profile["source_type"] = "document"
            biz_profile["doc_preview"] = text[:1000]

            return jsonify({"success": True, "data": biz_profile})

        # 表格文件：走原有流程
        max_rows = min(data.get("max_rows", 5000), 10000)
        rows = get_rows(file_path, max_rows=max_rows)

        if not rows:
            return jsonify({"success": False, "error": "文件没有数据行"}), 400

        # Step 1: 纯统计分析
        filename = os.path.basename(file_path)
        profile = build_data_profile(rows, filename=filename)

        # Step 2: LLM 因子提取
        doc_context = data.get("doc_context", "")
        factor_result = extract_factors(profile, doc_context=doc_context)

        # Step 3: 合并为 Business Profile
        biz_profile = build_business_profile(profile, factor_result)

        return jsonify({
            "success": True,
            "data": biz_profile,
        })

    except Exception as e:
        logger.error(f"Profile 生成失败: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500


@profiles_bp.route("/stats/<file_id>", methods=["GET"])
def get_data_stats(file_id: str):
    """
    仅获取纯统计 Profile（不调用 LLM）。
    适合快速预览数据特征。
    """
    file_path = _find_file(file_id)
    if not file_path:
        return jsonify({"success": False, "error": "文件不存在"}), 404

    try:
        rows = get_rows(file_path, max_rows=5000)
        if not rows:
            return jsonify({"success": False, "error": "文件没有数据行"}), 400

        filename = os.path.basename(file_path)
        profile = build_data_profile(rows, filename=filename)

        return jsonify({
            "success": True,
            "data": profile.to_dict(),
        })

    except Exception as e:
        logger.error(f"统计分析失败: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500
