"""
Crystal Ball — 报告生成管线

基于 LLM + 工具链 的 ReAct Agent，与仿真结果深度交互生成分析报告。
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from ..graph.provider import GraphProvider
from ..nlp.llm import LLMClient
from ...settings import settings
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.report")


@dataclass
class AnalysisTool:
    """报告 Agent 可调用的分析工具"""
    name: str
    description: str
    handler: Callable[..., str]


class ReportPipeline:
    """
    报告生成管线

    工作流：
    1. 收集仿真结果 + 图谱上下文
    2. ReAct 循环：LLM 决策 → 调用工具 → 收集结果
    3. 汇总为结构化分析报告
    """

    def __init__(
        self,
        provider: GraphProvider,
        llm: Optional[LLMClient] = None,
        max_tool_calls: int = 5,
        max_reflection_rounds: int = 2,
    ):
        self._provider = provider
        self._llm = llm or LLMClient()
        self._max_tool_calls = max_tool_calls
        self._max_reflection = max_reflection_rounds
        self._tools: Dict[str, AnalysisTool] = {}
        self._register_builtin_tools()

    def _register_builtin_tools(self):
        """注册内置分析工具"""
        self.register_tool(AnalysisTool(
            name="graph_search",
            description="在知识图谱中搜索相关实体和关系",
            handler=self._tool_graph_search,
        ))
        self.register_tool(AnalysisTool(
            name="graph_overview",
            description="获取图谱全貌（节点/边统计、标签分布）",
            handler=self._tool_graph_overview,
        ))
        self.register_tool(AnalysisTool(
            name="simulation_stats",
            description="查看仿真运行的统计数据（轮次、动作、KPI）",
            handler=self._tool_simulation_stats,
        ))
        self.register_tool(AnalysisTool(
            name="deep_analysis",
            description="对仿真数据进行深度归因分析",
            handler=self._tool_deep_analysis,
        ))

    def register_tool(self, tool: AnalysisTool):
        self._tools[tool.name] = tool

    def generate(
        self,
        graph_id: str,
        run_result: Dict[str, Any],
        requirement: str = "",
        on_progress: Optional[Callable[[str], None]] = None,
    ) -> Dict[str, Any]:
        """
        生成分析报告。

        Args:
            graph_id: 图谱 ID
            run_result: 仿真运行结果
            requirement: 用户对报告的具体要求
            on_progress: 进度回调

        Returns:
            {"report_id": str, "title": str, "sections": [...], "summary": str}
        """
        report_id = f"report_{uuid.uuid4().hex[:12]}"

        if on_progress:
            on_progress("正在收集分析上下文...")

        # 1. 收集上下文
        context = self._gather_context(graph_id, run_result)

        # 2. ReAct 循环
        tool_results: List[str] = []
        for i in range(self._max_tool_calls):
            if on_progress:
                on_progress(f"分析中... ({i + 1}/{self._max_tool_calls})")

            tool_call = self._decide_next_tool(context, requirement, tool_results)
            if not tool_call:
                break

            tool_name = tool_call.get("tool", "")
            tool_args = tool_call.get("args", {})

            tool = self._tools.get(tool_name)
            if tool:
                result = tool.handler(graph_id=graph_id, run_result=run_result, **tool_args)
                tool_results.append(f"[{tool_name}] {result}")
                logger.info(f"工具调用: {tool_name} → {len(result)} chars")
            else:
                break

        # 3. 生成报告
        if on_progress:
            on_progress("正在生成报告...")

        report = self._synthesize_report(
            context, requirement, tool_results, report_id
        )

        # 4. 保存
        report_dir = os.path.join(settings.upload_dir, "reports", report_id)
        os.makedirs(report_dir, exist_ok=True)
        with open(os.path.join(report_dir, "report.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        return report

    def _gather_context(self, graph_id: str, run_result: Dict[str, Any]) -> str:
        """收集图谱 + 仿真结果的上下文摘要"""
        stats = self._provider.get_stats(graph_id)
        lines = [
            f"图谱统计: {stats.get('node_count', 0)} 节点, {stats.get('edge_count', 0)} 边",
            f"标签分布: {json.dumps(stats.get('label_distribution', {}), ensure_ascii=False)}",
        ]

        if run_result:
            lines.append(f"仿真轮数: {run_result.get('max_rounds', '?')}")
            lines.append(f"Agent 数: {run_result.get('agent_count', '?')}")

        return "\n".join(lines)

    def _decide_next_tool(
        self, context: str, requirement: str, tool_results: List[str]
    ) -> Optional[Dict[str, Any]]:
        """让 LLM 决定下一步调用哪个工具"""
        tool_desc = "\n".join(
            f"- {t.name}: {t.description}" for t in self._tools.values()
        )
        prev = "\n".join(tool_results[-3:]) if tool_results else "无"

        prompt = f"""你是一个数据分析 Agent，正在为用户生成仿真分析报告。

可用工具：
{tool_desc}

已有上下文：
{context}

用户需求：{requirement or '生成全面的分析报告'}

已调用工具的结果：
{prev}

请决定下一步调用哪个工具。如果信息已经足够，返回 {{"tool": null}}。
否则返回 {{"tool": "工具名", "args": {{"query": "搜索词"}}}}。
"""
        try:
            result = self._llm.generate_json(prompt)
            if result.get("tool") is None:
                return None
            return result
        except Exception:
            return None

    def _synthesize_report(
        self,
        context: str,
        requirement: str,
        tool_results: List[str],
        report_id: str,
    ) -> Dict[str, Any]:
        """将所有信息合成为最终报告"""
        all_evidence = "\n\n".join(tool_results) if tool_results else "无工具调用结果"

        prompt = f"""基于以下信息生成一份专业的仿真分析报告。

## 背景
{context}

## 分析要求
{requirement or '生成全面的分析报告，包含关键发现、趋势分析、行动建议'}

## 工具收集的证据
{all_evidence}

请生成 JSON 格式的报告：
{{
  "title": "报告标题",
  "summary": "执行摘要（100字以内）",
  "sections": [
    {{
      "heading": "章节标题",
      "content": "章节内容（Markdown 格式）"
    }}
  ],
  "recommendations": ["建议1", "建议2", ...]
}}
"""
        try:
            report = self._llm.generate_json(prompt, temperature=0.5)
        except Exception as e:
            logger.error(f"报告生成失败: {e}")
            report = {
                "title": "分析报告",
                "summary": "报告生成遇到错误",
                "sections": [],
                "recommendations": [],
            }

        report["report_id"] = report_id
        return report

    # ── 内置工具实现 ──────────────────────────────

    def _tool_graph_search(self, graph_id: str, query: str = "", **kwargs) -> str:
        results = self._provider.search(graph_id, query or "关键实体和关系", limit=10)
        return json.dumps(results, ensure_ascii=False)

    def _tool_graph_overview(self, graph_id: str, **kwargs) -> str:
        stats = self._provider.get_stats(graph_id)
        return json.dumps(stats, ensure_ascii=False)

    def _tool_simulation_stats(self, run_result: Dict[str, Any] = None, **kwargs) -> str:
        if not run_result:
            return "无仿真结果"
        return json.dumps(run_result, ensure_ascii=False, default=str)[:3000]

    def _tool_deep_analysis(self, graph_id: str, run_result: Dict[str, Any] = None, query: str = "", **kwargs) -> str:
        """对齐图谱数据与仿真结果，进行深度归因"""
        graph_data = self._provider.search(graph_id, query or "核心因素 影响 关系", limit=5)
        prompt = f"""基于以下图谱搜索结果和仿真数据，进行深度归因分析：

图谱数据：{json.dumps(graph_data, ensure_ascii=False)[:1500]}

分析方向：{query or '找出关键影响因素'}

请返回 200 字以内的归因分析。
"""
        return self._llm.generate(prompt, temperature=0.3)
