"""
Crystal Ball — 图谱上下文提取

从知识图谱中提取与当前仿真/预测相关的实体和关系，
序列化为 LLM 可理解的文本 context，注入到仿真 prompt 中。

这是 Crystal Ball 的核心差异化能力：
  图谱结构作为推理的骨架 → 每一步仿真/预测都有结构化知识支撑。
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from ...utils.logger import get_logger

logger = get_logger("crystal_ball.graph.context")


class GraphContext:
    """从图谱中提取仿真上下文"""

    def __init__(self, provider=None):
        self._provider = provider

    @classmethod
    def from_default_provider(cls) -> "GraphContext":
        from ..graph.nx_provider import NetworkXProvider
        return cls(provider=NetworkXProvider())

    def extract_context(
        self,
        graph_id: str,
        scenario_description: str = "",
        max_nodes: int = 30,
        max_edges: int = 50,
    ) -> Dict[str, Any]:
        """
        从图谱提取结构化上下文。

        Returns:
            {
                "graph_id": str,
                "entities": [{"name", "type", "properties"}],
                "relations": [{"source", "target", "type"}],
                "ontology": {...},
                "stats": {"node_count", "edge_count", ...},
                "context_text": str,  # LLM-ready 文本
            }
        """
        if not graph_id or not self._provider:
            return self._empty_context()

        try:
            nodes = self._provider.get_nodes(graph_id)
            edges = self._provider.get_edges(graph_id)
            stats = self._provider.get_stats(graph_id)

            # 截断
            nodes = nodes[:max_nodes]
            edges = edges[:max_edges]

            entities = []
            for n in nodes:
                entities.append({
                    "name": n.name,
                    "type": n.labels[0] if n.labels else "Entity",
                    "properties": n.properties,
                })

            relations = []
            # 建 uuid → name 映射
            id_to_name = {n.uuid: n.name for n in nodes}
            for e in edges:
                src_name = id_to_name.get(e.source_uuid, e.source_uuid)
                tgt_name = id_to_name.get(e.target_uuid, e.target_uuid)
                relations.append({
                    "source": src_name,
                    "target": tgt_name,
                    "type": e.relation_type,
                })

            # 生成 LLM-ready context text
            context_text = self._build_context_text(entities, relations, stats)

            return {
                "graph_id": graph_id,
                "entities": entities,
                "relations": relations,
                "stats": stats,
                "context_text": context_text,
            }

        except Exception as e:
            logger.warning(f"图谱上下文提取失败 ({graph_id}): {e}")
            return self._empty_context()

    def _build_context_text(
        self,
        entities: List[Dict],
        relations: List[Dict],
        stats: Dict,
    ) -> str:
        """将图谱数据序列化为 LLM 可理解的结构化文本"""
        lines = []
        lines.append(f"知识图谱包含 {stats.get('node_count', 0)} 个实体，"
                     f"{stats.get('edge_count', 0)} 条关系。")
        lines.append("")

        # 按类型分组实体
        by_type: Dict[str, List[Dict]] = {}
        for e in entities:
            by_type.setdefault(e["type"], []).append(e)

        lines.append("## 实体")
        for etype, elist in by_type.items():
            lines.append(f"\n### {etype} ({len(elist)} 个)")
            for e in elist[:15]:  # 每类最多 15 个
                props = e.get("properties", {})
                props_str = ""
                if props:
                    # 取前 5 个属性
                    items = list(props.items())[:5]
                    props_str = " | " + ", ".join(
                        f"{k}={v}" for k, v in items
                    )
                lines.append(f"  - {e['name']}{props_str}")

        if relations:
            lines.append("\n## 关系")
            # 按类型分组
            rel_by_type: Dict[str, List[Dict]] = {}
            for r in relations:
                rel_by_type.setdefault(r["type"], []).append(r)

            for rtype, rlist in rel_by_type.items():
                lines.append(f"\n### {rtype}")
                for r in rlist[:10]:
                    lines.append(f"  - {r['source']} → {r['target']}")

        return "\n".join(lines)

    def find_relevant_graph(self, scenario_description: str = "") -> Optional[str]:
        """
        找到最相关的图谱。当前策略：返回最近创建的图谱。
        未来可以用语义匹配。
        """
        if not self._provider:
            return None
        try:
            graphs = self._provider.list_graphs()
            if graphs:
                # 返回最新的一个
                return graphs[-1].get("graph_id") or graphs[-1].get("id")
        except Exception:
            pass
        return None

    def _empty_context(self) -> Dict[str, Any]:
        return {
            "graph_id": None,
            "entities": [],
            "relations": [],
            "stats": {"node_count": 0, "edge_count": 0},
            "context_text": "",
        }
