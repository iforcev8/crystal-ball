"""
Crystal Ball — LLM 趋势预测器

不使用多 Agent 仿真，而是直接让 LLM 根据历史数据 profile、
场景描述和 What-if 变量，预测未来 N 轮的 KPI 走势。

适用于快速 What-if 分析，无需完整的 OASIS / 多 Agent 框架。
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List, Optional

from ...core.nlp.llm import LLMClient
from ...settings import settings
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.forecaster")


FORECAST_SYSTEM_PROMPT = """\
你是一个商业数据分析专家。用户会给你一段业务背景、数据 profile、知识图谱上下文、
以及一组 What-if 变量设置。你的任务是基于这些信息，预测未来趋势。

**重要**: 知识图谱中包含该业务领域的核心实体和关系结构，
你的预测必须基于这些实体间的真实关系进行推理，而非凭空想象。

输出要求：返回 YAML 格式，包含以下字段：

```yaml
summary: "一段话总结预测结论"
kpis:
  - name: "KPI名称"
    baseline: 当前基线值（数字）
    forecast: 预测值（数字）
    change_pct: 变化百分比（数字，如 12.5 表示 +12.5%）
    confidence: 置信度（0-1 之间的小数）

rounds:
  - round: 1
    description: "本轮发生的关键事件"
    kpi_snapshot:
      KPI名称1: 值
      KPI名称2: 值

  - round: 2
    description: "..."
    kpi_snapshot:
      KPI名称1: 值
      KPI名称2: 值

insights:
  - "洞察1"
  - "洞察2"
  - "洞察3"

risks:
  - "风险1"
  - "风险2"

recommendations:
  - "建议1"
  - "建议2"
```

要求：
1. KPI 名称要从用户提供的 kpi_columns 或数据特征中提取
2. 预测值要基于数据趋势和变量设置合理推算
3. rounds 数量 = 用户指定的 max_rounds
4. 每轮描述要有因果逻辑，不要笼统
5. insights 提供可操作的分析洞察
6. risks 识别可能的风险
7. recommendations 给出具体建议
"""


class BusinessForecaster:
    """LLM 驱动的业务趋势预测器"""

    def __init__(self, llm: Optional[LLMClient] = None):
        self._llm = llm or LLMClient()

    def forecast(
        self,
        scenario_description: str,
        variables: Dict[str, Any],
        variable_defs: List[Dict[str, Any]],
        data_profile: Optional[Dict[str, Any]] = None,
        business_summary: str = "",
        kpi_columns: Optional[List[str]] = None,
        max_rounds: int = 10,
        graph_id: Optional[str] = None,
        graph_context_text: str = "",
    ) -> Dict[str, Any]:
        """
        执行一次 LLM 趋势预测。

        Args:
            scenario_description: 场景描述文本
            variables: 当前 What-if 变量值 {key: value}
            variable_defs: 变量定义列表 [{key, label, type, ...}]
            data_profile: 数据 profile（行数、列统计等）
            business_summary: 业务摘要
            kpi_columns: 核心 KPI 列名
            max_rounds: 预测轮次
            graph_id: 关联的图谱 ID（用于自动加载图谱上下文）
            graph_context_text: 预先提取的图谱上下文文本

        Returns:
            预测结果 dict
        """
        # 如果提供了 graph_id 但没有 context_text，自动加载
        if graph_id and not graph_context_text:
            try:
                from ..graph.context import GraphContext
                gc = GraphContext.from_default_provider()
                ctx = gc.extract_context(graph_id, scenario_description)
                graph_context_text = ctx.get("context_text", "")
            except Exception as e:
                logger.warning(f"图谱上下文加载失败: {e}")

        # 如果还没有图谱上下文，尝试自动找最相关的图谱
        if not graph_context_text:
            try:
                from ..graph.context import GraphContext
                gc = GraphContext.from_default_provider()
                auto_gid = gc.find_relevant_graph(scenario_description)
                if auto_gid:
                    ctx = gc.extract_context(auto_gid, scenario_description)
                    graph_context_text = ctx.get("context_text", "")
                    logger.info(f"自动关联图谱: {auto_gid}")
            except Exception as e:
                logger.debug(f"自动图谱查找失败: {e}")
        # 构建变量描述
        var_lines = []
        for vdef in variable_defs:
            key = vdef.get("key", "")
            label = vdef.get("label", key)
            val = variables.get(key, vdef.get("default"))
            unit = vdef.get("unit", "")
            if vdef.get("type") == "multi-select":
                if isinstance(val, list):
                    val_str = "、".join(str(v) for v in val)
                else:
                    val_str = str(val)
            else:
                val_str = f"{val}{unit}"
            desc = vdef.get("description", "")
            var_lines.append(f"- {label}: {val_str}" + (f" ({desc})" if desc else ""))

        variables_text = "\n".join(var_lines) if var_lines else "(无变量)"

        # 数据 profile 摘要
        profile_text = ""
        if data_profile:
            profile_text = f"""
数据规模: {data_profile.get('row_count', '?')} 行 × {data_profile.get('col_count', '?')} 列
数值列: {', '.join(data_profile.get('numeric_columns', [])[:10])}
分类列: {', '.join(data_profile.get('categorical_columns', [])[:10])}
"""
            if data_profile.get("trends"):
                trend_lines = []
                for t in data_profile["trends"][:5]:
                    trend_lines.append(
                        f"  - {t.get('column', '?')}: {t.get('description', '')} "
                        f"({t.get('start_avg', '?')} → {t.get('end_avg', '?')})"
                    )
                profile_text += "历史趋势:\n" + "\n".join(trend_lines)

        kpi_text = ""
        if kpi_columns:
            kpi_text = f"\n核心 KPI 指标: {', '.join(kpi_columns)}"

        # 图谱上下文
        graph_section = ""
        if graph_context_text:
            graph_section = f"""
## 业务知识图谱
以下是从知识图谱中提取的业务实体和关系结构，你的预测必须基于这些实体间的关系进行因果推理：

{graph_context_text}
"""

        user_prompt = f"""## 业务背景
{business_summary or '(未提供)'}

## 数据 Profile
{profile_text or '(未提供)'}
{kpi_text}
{graph_section}
## 场景描述
{scenario_description}

## What-if 变量设置
{variables_text}

## 预测要求
请预测未来 {max_rounds} 轮的业务走势。每轮代表一个时间周期（如一天/一周）。
基于知识图谱中的实体关系进行因果链推理，确保预测结论有图谱结构支撑。
"""

        try:
            result = self._llm.generate_yaml(
                user_prompt,
                system=FORECAST_SYSTEM_PROMPT,
            )
            if not isinstance(result, dict):
                logger.warning(f"预测返回非 dict: {type(result)}")
                return self._fallback_forecast(max_rounds, kpi_columns)

            # 标准化
            result.setdefault("summary", "预测完成")
            result.setdefault("kpis", [])
            result.setdefault("rounds", [])
            result.setdefault("insights", [])
            result.setdefault("risks", [])
            result.setdefault("recommendations", [])

            return result

        except Exception as e:
            logger.error(f"LLM 预测失败: {e}")
            return self._fallback_forecast(max_rounds, kpi_columns)

    def _fallback_forecast(
        self, max_rounds: int, kpi_columns: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """LLM 不可用时的降级预测"""
        kpis = kpi_columns or ["GMV", "订单数", "转化率"]
        return {
            "summary": "LLM 预测不可用，返回占位数据。请检查 LLM 配置。",
            "kpis": [
                {"name": k, "baseline": 0, "forecast": 0, "change_pct": 0, "confidence": 0}
                for k in kpis
            ],
            "rounds": [
                {"round": r, "description": f"第 {r} 轮（占位）", "kpi_snapshot": {}}
                for r in range(1, max_rounds + 1)
            ],
            "insights": ["LLM 预测服务不可用"],
            "risks": [],
            "recommendations": ["请检查 LLM API 配置"],
        }


# 全局单例
_forecaster: Optional[BusinessForecaster] = None


def get_forecaster() -> BusinessForecaster:
    global _forecaster
    if _forecaster is None:
        _forecaster = BusinessForecaster()
    return _forecaster
