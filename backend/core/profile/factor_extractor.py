"""
Crystal Ball — 因子提取器

使用 LLM 从 DataProfile 中提取业务影响因子（Factors），
生成 Business Profile 摘要。

LLM 输入输出均使用 YAML 格式以节省 tokens。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import yaml

from ..nlp.llm import LLMClient
from .data_profiler import DataProfile
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.profile.factor_extractor")


SYSTEM_PROMPT = """\
你是一个商业数据分析专家。你的任务是从数据统计摘要中提取影响业务的关键因子。

要求：
1. 从数值列中提取可调控的因子（如价格、库存、折扣等）
2. 从分类列中提取维度因子（如渠道、品类、地区等）
3. 从时间趋势中推断隐含因子（如季节性、增长趋势等）
4. 为每个因子生成 impact_hint（基于数据特征推断的影响说明）
5. 严格按 YAML 格式返回，不要添加任何额外说明

返回格式（YAML）：
business_summary: 一段话描述这份数据的业务背景（50字以内）
domain: 推断的业务领域（如 电商/零售/金融）
kpi_columns:
  - column_name（最可能作为核心KPI的列名）
factors:
  - id: f_xxx
    name: 因子中文名
    source: data
    type: numeric / categorical / boolean
    current_value: 当前值（从数据均值或众数推断）
    unit: 单位（如 元/% 等，没有则留空）
    range: [最小值, 最大值]（仅 numeric）
    options: [选项1, 选项2]（仅 categorical）
    step: 调节步长（仅 numeric）
    description: 简短描述
    impact_hint: 基于数据推断的影响说明
"""

EXTRACT_TEMPLATE = """\
以下是一份数据集的统计摘要，请分析并提取因子：

{profile_text}

{doc_context}

请返回 YAML 格式的因子列表。
"""


def extract_factors(
    profile: DataProfile,
    doc_context: str = "",
    llm: Optional[LLMClient] = None,
) -> Dict[str, Any]:
    """
    从 DataProfile 提取业务因子。

    Args:
        profile: 数据统计 Profile
        doc_context: 可选的文档上下文（从上传的文档中提取）
        llm: LLM 客户端

    Returns:
        {
            "business_summary": "...",
            "domain": "...",
            "kpi_columns": [...],
            "factors": [...]
        }
    """
    client = llm or LLMClient()

    profile_text = profile.to_summary_text()
    doc_section = f"补充文档信息:\n{doc_context}" if doc_context else ""

    prompt = EXTRACT_TEMPLATE.format(
        profile_text=profile_text,
        doc_context=doc_section,
    )

    logger.info(f"提取因子中... (数据集: {profile.filename}, {profile.row_count} 行)")

    try:
        result = client.generate_yaml(
            prompt=prompt,
            system=SYSTEM_PROMPT,
            temperature=0.3,
        )

        if not isinstance(result, dict):
            logger.warning(f"LLM 返回非字典结果: {type(result)}")
            return _fallback_factors(profile)

        # 验证 + 补全
        factors = result.get("factors", [])
        for i, f in enumerate(factors):
            if "id" not in f:
                f["id"] = f"f_{i}"
            if "source" not in f:
                f["source"] = "data"

        logger.info(f"因子提取完成: {len(factors)} 个因子")
        return result

    except Exception as e:
        logger.error(f"LLM 因子提取失败: {e}")
        return _fallback_factors(profile)


def _fallback_factors(profile: DataProfile) -> Dict[str, Any]:
    """LLM 不可用时的降级方案：基于统计信息生成基础因子"""
    factors = []

    for col in profile.columns:
        if col.dtype == "numeric":
            factors.append({
                "id": f"f_{col.name}",
                "name": col.name,
                "source": "data",
                "type": "numeric",
                "current_value": col.mean if col.mean is not None else 0,
                "unit": "",
                "range": [col.min_val or 0, col.max_val or 100],
                "step": round((col.max_val - col.min_val) / 20, 2) if col.min_val is not None and col.max_val is not None and col.max_val != col.min_val else 1,
                "description": f"数值列 {col.name}",
                "impact_hint": f"范围 [{col.min_val}, {col.max_val}], 均值 {col.mean}",
            })
        elif col.dtype == "categorical" and col.top_values:
            factors.append({
                "id": f"f_{col.name}",
                "name": col.name,
                "source": "data",
                "type": "categorical",
                "current_value": col.top_values[0][0] if col.top_values else "",
                "options": [v for v, _ in col.top_values[:10]],
                "description": f"分类列 {col.name} ({col.unique} 个取值)",
                "impact_hint": "",
            })

    return {
        "business_summary": f"数据集 {profile.filename}，共 {profile.row_count} 行",
        "domain": "未知",
        "kpi_columns": profile.numeric_columns[:2],
        "factors": factors,
    }


def build_business_profile(
    profile: DataProfile,
    factor_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    合并 DataProfile + 因子提取结果，生成完整的 Business Profile。

    这是交给仿真引擎的核心输入。
    """
    return {
        "business_summary": factor_result.get("business_summary", ""),
        "domain": factor_result.get("domain", ""),
        "data_profile": {
            "filename": profile.filename,
            "row_count": profile.row_count,
            "col_count": profile.col_count,
            "time_column": profile.time_column,
            "numeric_columns": profile.numeric_columns,
            "categorical_columns": profile.categorical_columns,
            "trends": profile.trends,
        },
        "kpi_columns": factor_result.get("kpi_columns", []),
        "factors": factor_result.get("factors", []),
        "summary_text": profile.to_summary_text(),
    }
