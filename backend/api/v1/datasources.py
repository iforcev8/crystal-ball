"""
Crystal Ball — 数据源 API

Excel/CSV/文本文件上传 → 解析 → LLM 映射 → 知识图谱
"""

from __future__ import annotations

import os
import uuid

from flask import Blueprint, jsonify, request

from ...core.data.table_parser import parse_file, get_rows, TableInfo
from ...core.data.table_mapper import TableMapper
from ...core.graph.builder import GraphBuilder
from ...settings import settings
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.api.datasources")
datasources_bp = Blueprint("datasources", __name__)

# 上传文件暂存目录
UPLOAD_DIR = os.path.join(settings.upload_dir, "tables")
DOCS_DIR = os.path.join(settings.upload_dir, "docs")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(DOCS_DIR, exist_ok=True)

# 支持的文件类型
TABLE_EXTS = {".xlsx", ".xls", ".csv"}
DOC_EXTS = {".md", ".txt", ".pdf"}


# ═══════════ Excel/CSV 数据源 ═══════════

@datasources_bp.route("/upload", methods=["POST"])
def upload_table():
    """
    上传 Excel 或 CSV 文件，返回解析结果和映射建议。

    返回:
    {
        "file_id": "tbl_xxx",
        "table_info": {...},
        "mapping": {...}     // LLM 自动生成的映射方案
    }
    """
    if "file" not in request.files:
        return jsonify({"success": False, "error": "请上传文件"}), 400

    file = request.files["file"]
    filename = file.filename or "upload.xlsx"
    ext = os.path.splitext(filename)[1].lower()

    if ext not in TABLE_EXTS:
        return jsonify({"success": False, "error": f"不支持的格式: {ext}（支持 .xlsx, .xls, .csv）"}), 400

    # 保存文件
    file_id = f"tbl_{uuid.uuid4().hex[:12]}"
    safe_name = f"{file_id}{ext}"
    file_path = os.path.join(UPLOAD_DIR, safe_name)
    file.save(file_path)

    try:
        # 解析表格
        table_info = parse_file(file_path)

        # LLM 自动分析映射（仅小数据集自动执行，大文件跳过以加速上传）
        mapping = None
        domain_hint = request.form.get("domain", "")
        skip_mapping = request.form.get("skip_mapping", "").lower() in ("1", "true")
        if not skip_mapping:
            try:
                mapper = TableMapper()
                mapping = mapper.analyze_table(
                    columns=table_info.columns,
                    preview=table_info.preview,
                    domain_hint=domain_hint,
                )
            except Exception as e:
                logger.warning(f"LLM 映射分析失败（不影响上传）: {e}")

        return jsonify({
            "success": True,
            "data": {
                "file_id": file_id,
                "filename": filename,
                "file_path": file_path,
                "table_info": {
                    "row_count": table_info.row_count,
                    "columns": table_info.columns,
                    "preview": table_info.preview,
                    "sheet_name": table_info.sheet_name,
                },
                "mapping": mapping,
            },
        })

    except Exception as e:
        logger.error(f"表格解析失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@datasources_bp.route("/preview/<file_id>", methods=["GET"])
def preview_table(file_id: str):
    """预览已上传的表格数据"""
    # 查找文件
    for fname in os.listdir(UPLOAD_DIR):
        if fname.startswith(file_id):
            file_path = os.path.join(UPLOAD_DIR, fname)
            table_info = parse_file(file_path, preview_rows=20)
            return jsonify({
                "success": True,
                "data": {
                    "row_count": table_info.row_count,
                    "columns": table_info.columns,
                    "preview": table_info.preview,
                },
            })
    return jsonify({"success": False, "error": "文件不存在"}), 404


@datasources_bp.route("/build-graph", methods=["POST"])
def build_graph_from_table():
    """
    从已上传的表格构建知识图谱。

    请求体:
    {
        "file_id": "tbl_xxx",
        "mapping": {...},          // analyze_table 返回的映射（可修改后传回）
        "graph_name": "商品图谱",
        "project_id": "proj_xxx"   // 可选：关联到项目
    }
    """
    data = request.get_json() or {}
    file_id = data.get("file_id")
    mapping = data.get("mapping")

    if not file_id or not mapping:
        return jsonify({"success": False, "error": "请提供 file_id 和 mapping"}), 400

    # 查找文件
    file_path = None
    for fname in os.listdir(UPLOAD_DIR):
        if fname.startswith(file_id):
            file_path = os.path.join(UPLOAD_DIR, fname)
            break

    if not file_path or not os.path.exists(file_path):
        return jsonify({"success": False, "error": "文件不存在"}), 404

    try:
        # 读取全部数据
        rows = get_rows(file_path)
        graph_name = data.get("graph_name", "表格知识图谱")

        # 选择图谱后端
        provider = _get_graph_provider()
        builder = GraphBuilder(provider)

        graph_id = builder.build_from_table(
            rows=rows,
            mapping=mapping,
            graph_name=graph_name,
            ontology=mapping.get("ontology"),
        )

        return jsonify({
            "success": True,
            "data": {
                "graph_id": graph_id,
                "row_count": len(rows),
                "entity_types": [m["entity_type"] for m in mapping.get("entity_mappings", [])],
            },
        })

    except Exception as e:
        logger.error(f"图谱构建失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@datasources_bp.route("/analyze-mapping", methods=["POST"])
def analyze_mapping():
    """
    重新分析映射（用户修改了领域提示后重新请求）。

    请求体:
    {
        "file_id": "tbl_xxx",
        "domain": "电商母婴"
    }
    """
    data = request.get_json() or {}
    file_id = data.get("file_id")

    if not file_id:
        return jsonify({"success": False, "error": "请提供 file_id"}), 400

    file_path = None
    for fname in os.listdir(UPLOAD_DIR):
        if fname.startswith(file_id):
            file_path = os.path.join(UPLOAD_DIR, fname)
            break

    if not file_path:
        return jsonify({"success": False, "error": "文件不存在"}), 404

    try:
        table_info = parse_file(file_path)
        mapper = TableMapper()
        mapping = mapper.analyze_table(
            columns=table_info.columns,
            preview=table_info.preview,
            domain_hint=data.get("domain", ""),
        )
        return jsonify({"success": True, "data": {"mapping": mapping}})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ═══════════ 非结构化文档上传 ═══════════

@datasources_bp.route("/upload-doc", methods=["POST"])
def upload_document():
    """
    上传非结构化文档（.md/.txt/.pdf），解析文本并构建知识图谱。

    返回:
    {
        "file_id": "doc_xxx",
        "filename": "...",
        "text_length": 12345,
        "preview": "前500字...",
        "graph_id": "cb_xxx"  (如果 auto_graph=true)
    }
    """
    if "file" not in request.files:
        return jsonify({"success": False, "error": "请上传文件"}), 400

    file = request.files["file"]
    filename = file.filename or "upload.txt"
    ext = os.path.splitext(filename)[1].lower()

    if ext not in DOC_EXTS:
        return jsonify({
            "success": False,
            "error": f"不支持的格式: {ext}（支持 .md, .txt, .pdf）",
        }), 400

    # 保存文件
    file_id = f"doc_{uuid.uuid4().hex[:12]}"
    safe_name = f"{file_id}{ext}"
    file_path = os.path.join(DOCS_DIR, safe_name)
    file.save(file_path)

    try:
        # 解析文本内容
        text = _extract_text(file_path, ext)
        if not text.strip():
            return jsonify({"success": False, "error": "文档内容为空"}), 400

        # 是否自动构建图谱
        auto_graph = request.form.get("auto_graph", "true").lower() in ("1", "true")
        domain_hint = request.form.get("domain", "")
        graph_id = None

        if auto_graph:
            provider = _get_graph_provider()
            builder = GraphBuilder(provider)

            # 自动生成本体
            ontology = builder.generate_ontology(text, domain_hint=domain_hint)

            # 构建图谱
            graph_name = request.form.get("graph_name", filename)
            graph_id = builder.build(
                text=text,
                ontology=ontology,
                graph_name=graph_name,
            )

        return jsonify({
            "success": True,
            "data": {
                "file_id": file_id,
                "filename": filename,
                "text_length": len(text),
                "preview": text[:500],
                "graph_id": graph_id,
            },
        })

    except Exception as e:
        logger.error(f"文档处理失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@datasources_bp.route("/doc/<file_id>/build-graph", methods=["POST"])
def build_graph_from_doc(file_id: str):
    """
    从已上传的文档手动构建图谱（auto_graph=false 时使用）。

    请求体:
    {
        "domain": "电商",
        "graph_name": "业务文档图谱",
        "chunk_size": 500
    }
    """
    # 查找文件
    file_path = None
    for fname in os.listdir(DOCS_DIR):
        if fname.startswith(file_id):
            file_path = os.path.join(DOCS_DIR, fname)
            break

    if not file_path or not os.path.exists(file_path):
        return jsonify({"success": False, "error": "文档不存在"}), 404

    data = request.get_json() or {}
    ext = os.path.splitext(file_path)[1].lower()

    try:
        text = _extract_text(file_path, ext)
        provider = _get_graph_provider()
        builder = GraphBuilder(provider)

        ontology = builder.generate_ontology(text, domain_hint=data.get("domain", ""))
        graph_id = builder.build(
            text=text,
            ontology=ontology,
            graph_name=data.get("graph_name", os.path.basename(file_path)),
            chunk_size=data.get("chunk_size", 500),
        )

        return jsonify({
            "success": True,
            "data": {"graph_id": graph_id},
        })

    except Exception as e:
        logger.error(f"文档图谱构建失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


def _extract_text(file_path: str, ext: str) -> str:
    """从文件提取纯文本"""
    from ...core.nlp.text import extract_text_from_md

    if ext == ".pdf":
        return _extract_pdf_text(file_path)
    elif ext == ".md":
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
        return extract_text_from_md(raw)
    else:  # .txt
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


def _extract_pdf_text(file_path: str) -> str:
    """从 PDF 提取文本（尝试多种方式）"""
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            pages = [p.extract_text() or "" for p in pdf.pages]
        return "\n\n".join(pages)
    except ImportError:
        # fallback: 简单二进制文本提取
        logger.warning("pdfplumber 未安装，PDF 解析能力有限。pip install pdfplumber 可获得完整支持。")
        with open(file_path, "rb") as f:
            content = f.read()
        # 简单提取可见文本
        import re
        text_parts = re.findall(rb'\(([^)]+)\)', content)
        return " ".join(p.decode("latin-1", errors="replace") for p in text_parts)


# ═══════════ 图谱数据查询 ═══════════

@datasources_bp.route("/delete/<file_id>", methods=["DELETE"])
def delete_datasource(file_id: str):
    """删除已上传的数据源（表格或文档）"""
    deleted = False

    # 尝试在 tables 目录查找
    for fname in os.listdir(UPLOAD_DIR):
        if fname.startswith(file_id):
            fpath = os.path.join(UPLOAD_DIR, fname)
            os.remove(fpath)
            deleted = True
            logger.info(f"删除表格文件: {fpath}")
            break

    # 尝试在 docs 目录查找
    if not deleted:
        for fname in os.listdir(DOCS_DIR):
            if fname.startswith(file_id):
                fpath = os.path.join(DOCS_DIR, fname)
                os.remove(fpath)
                deleted = True
                logger.info(f"删除文档文件: {fpath}")
                break

    if not deleted:
        return jsonify({"success": False, "error": "文件不存在"}), 404

    return jsonify({"success": True, "data": {"file_id": file_id}})


@datasources_bp.route("/preview-doc/<file_id>", methods=["GET"])
def preview_doc(file_id: str):
    """预览已上传的文档内容"""
    file_path = None
    for fname in os.listdir(DOCS_DIR):
        if fname.startswith(file_id):
            file_path = os.path.join(DOCS_DIR, fname)
            break

    if not file_path or not os.path.exists(file_path):
        return jsonify({"success": False, "error": "文档不存在"}), 404

    ext = os.path.splitext(file_path)[1].lower()
    text = _extract_text(file_path, ext)

    return jsonify({
        "success": True,
        "data": {
            "file_id": file_id,
            "text": text,
            "text_length": len(text),
        },
    })


@datasources_bp.route("/graph/<graph_id>", methods=["GET"])
def get_graph_data(graph_id: str):
    """
    获取图谱的节点和边数据（用于前端可视化）。

    返回:
    {
        "nodes": [{"uuid", "name", "labels", ...}],
        "edges": [{"uuid", "source_uuid", "target_uuid", "relation_type", ...}],
        "stats": {"node_count", "edge_count", ...}
    }
    """
    try:
        provider = _get_graph_provider()
        nodes = provider.get_nodes(graph_id)
        edges = provider.get_edges(graph_id)
        stats = provider.get_stats(graph_id)
        return jsonify({
            "success": True,
            "data": {
                "nodes": [n.to_dict() for n in nodes],
                "edges": [e.to_dict() for e in edges],
                "stats": stats,
            },
        })
    except Exception as e:
        logger.error(f"获取图谱数据失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@datasources_bp.route("/graphs", methods=["GET"])
def list_graphs():
    """列出所有图谱"""
    try:
        provider = _get_graph_provider()
        graphs = provider.list_graphs()
        return jsonify({"success": True, "data": graphs})
    except Exception as e:
        logger.error(f"列出图谱失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


# ═══════════ 工具函数 ═══════════

def _get_graph_provider():
    """获取图谱后端（NetworkX）"""
    from ...core.graph.nx_provider import NetworkXProvider
    return NetworkXProvider()
