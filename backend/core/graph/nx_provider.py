"""
Crystal Ball — NetworkX 图谱实现

基于 NetworkX 的 GraphProvider 实现。
优点：
  - 图结构稳定：一旦写入不会因 LLM 调用而变化
  - 持久化为 JSON（node_link_data 格式），可靠且可读
  - 内置图算法：社区检测、中心性分析、路径查询
  - 纯 Python，无外部服务依赖
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any, Dict, List, Optional

import networkx as nx

from .provider import GraphEdge, GraphNode, GraphProvider
from ...settings import settings
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.graph.nx")


class NetworkXProvider(GraphProvider):
    """NetworkX 图谱后端 — 稳定、可持久化、内置图算法"""

    def __init__(self, db_dir: Optional[str] = None):
        self._db_dir = db_dir or os.path.join(settings.upload_dir, "graph_db")
        os.makedirs(self._db_dir, exist_ok=True)

        # 元数据文件
        self._meta_path = os.path.join(self._db_dir, "graphs_meta.json")
        self._meta = self._load_meta()

        # 已加载的图缓存 {graph_id: nx.DiGraph}
        self._graphs: Dict[str, nx.DiGraph] = {}

    # ── 持久化 ──────────────────────────────────

    def _load_meta(self) -> Dict[str, Any]:
        if os.path.exists(self._meta_path):
            with open(self._meta_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _save_meta(self):
        with open(self._meta_path, "w", encoding="utf-8") as f:
            json.dump(self._meta, f, ensure_ascii=False, indent=2)

    def _graph_path(self, graph_id: str) -> str:
        return os.path.join(self._db_dir, f"{graph_id}.json")

    def _load_graph(self, graph_id: str) -> nx.DiGraph:
        """加载图谱（带缓存）"""
        if graph_id in self._graphs:
            return self._graphs[graph_id]

        path = self._graph_path(graph_id)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            G = nx.node_link_graph(data, directed=True, edges="edges")
        else:
            G = nx.DiGraph()

        self._graphs[graph_id] = G
        return G

    def _save_graph(self, graph_id: str):
        """持久化图谱到磁盘"""
        G = self._graphs.get(graph_id)
        if G is None:
            return
        data = nx.node_link_data(G, edges="edges")
        path = self._graph_path(graph_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ── GraphProvider 接口实现 ───────────────────

    def create_graph(self, name: str, description: str = "") -> str:
        graph_id = f"cb_{uuid.uuid4().hex[:16]}"

        G = nx.DiGraph(name=name, description=description)
        self._graphs[graph_id] = G

        self._meta[graph_id] = {
            "name": name,
            "description": description,
            "ontology": None,
        }
        self._save_meta()
        self._save_graph(graph_id)

        logger.info(f"创建图谱: {graph_id} ({name})")
        return graph_id

    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> None:
        if graph_id not in self._meta:
            raise ValueError(f"图谱不存在: {graph_id}")
        self._meta[graph_id]["ontology"] = ontology
        self._save_meta()

    def add_episode(self, graph_id: str, text: str, source: str = "document") -> None:
        """兼容接口 — 不推荐直接使用，请用 add_entities_batch"""
        logger.warning("add_episode 已不推荐，请使用 add_entities_batch")

    def add_entities_batch(
        self,
        graph_id: str,
        entities: List[Dict[str, Any]],
        relations: List[Dict[str, Any]],
    ) -> Dict[str, int]:
        """
        批量写入实体和关系（去重后的结果）。

        Args:
            entities: [{"name", "label", "properties": {}}]
            relations: [{"source", "target", "type", "properties": {}}]

        Returns:
            {"entities_added": int, "relations_added": int}
        """
        G = self._load_graph(graph_id)
        entities_added = 0
        relations_added = 0

        # 写入实体节点
        for entity in entities:
            name = entity.get("name", "").strip()
            if not name:
                continue
            node_id = name  # 用名称作为节点 ID（天然去重）
            if not G.has_node(node_id):
                G.add_node(
                    node_id,
                    uuid=uuid.uuid4().hex[:12],
                    label=entity.get("label", "Entity"),
                    properties=entity.get("properties", {}),
                )
                entities_added += 1
            else:
                # 合并属性（已有节点追加新属性）
                existing_props = G.nodes[node_id].get("properties", {})
                new_props = entity.get("properties", {})
                merged = {**existing_props, **new_props}
                G.nodes[node_id]["properties"] = merged

        # 写入关系
        for rel in relations:
            src = rel.get("source", "").strip()
            tgt = rel.get("target", "").strip()
            rtype = rel.get("type", "RELATED_TO")
            if not src or not tgt:
                continue
            # 确保源和目标节点存在
            if not G.has_node(src):
                G.add_node(src, uuid=uuid.uuid4().hex[:12], label="Entity", properties={})
            if not G.has_node(tgt):
                G.add_node(tgt, uuid=uuid.uuid4().hex[:12], label="Entity", properties={})

            # 检查重复边
            if not G.has_edge(src, tgt) or G[src][tgt].get("relation_type") != rtype:
                G.add_edge(
                    src, tgt,
                    uuid=uuid.uuid4().hex[:12],
                    relation_type=rtype,
                    properties=rel.get("properties", {}),
                )
                relations_added += 1

        self._save_graph(graph_id)
        logger.info(f"批量写入: +{entities_added} 实体, +{relations_added} 关系 (图谱 {graph_id})")
        return {"entities_added": entities_added, "relations_added": relations_added}

    def search(self, graph_id: str, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """基于名称/属性的简单搜索"""
        G = self._load_graph(graph_id)
        query_lower = query.lower()
        results = []

        for node_id, data in G.nodes(data=True):
            name = str(node_id)
            props_str = json.dumps(data.get("properties", {}), ensure_ascii=False)
            if query_lower in name.lower() or query_lower in props_str.lower():
                results.append({
                    "uuid": data.get("uuid", ""),
                    "name": name,
                    "label": data.get("label", "Entity"),
                    "properties": data.get("properties", {}),
                    "score": 1.0 if query_lower in name.lower() else 0.5,
                })
                if len(results) >= limit:
                    break

        return results

    def get_nodes(self, graph_id: str) -> List[GraphNode]:
        G = self._load_graph(graph_id)
        nodes = []
        for node_id, data in G.nodes(data=True):
            nodes.append(GraphNode(
                uuid=data.get("uuid", str(node_id)),
                name=str(node_id),
                labels=[data.get("label", "Entity")],
                properties=data.get("properties", {}),
            ))
        return nodes

    def get_edges(self, graph_id: str) -> List[GraphEdge]:
        G = self._load_graph(graph_id)
        edges = []
        # 建 name → uuid 映射
        name_to_uuid = {
            node_id: data.get("uuid", str(node_id))
            for node_id, data in G.nodes(data=True)
        }
        for src, tgt, data in G.edges(data=True):
            edges.append(GraphEdge(
                uuid=data.get("uuid", ""),
                source_uuid=name_to_uuid.get(src, str(src)),
                target_uuid=name_to_uuid.get(tgt, str(tgt)),
                relation_type=data.get("relation_type", ""),
                properties=data.get("properties", {}),
            ))
        return edges

    def get_stats(self, graph_id: str) -> Dict[str, Any]:
        G = self._load_graph(graph_id)
        stats = {
            "node_count": G.number_of_nodes(),
            "edge_count": G.number_of_edges(),
        }

        if G.number_of_nodes() > 0:
            # 度中心性 — 找关键实体
            try:
                centrality = nx.degree_centrality(G)
                top_entities = sorted(centrality.items(), key=lambda x: -x[1])[:5]
                stats["key_entities"] = [
                    {"name": name, "centrality": round(score, 3)}
                    for name, score in top_entities
                ]
            except Exception:
                stats["key_entities"] = []

            # 标签分布
            label_counts: Dict[str, int] = {}
            for _, data in G.nodes(data=True):
                lbl = data.get("label", "Entity")
                label_counts[lbl] = label_counts.get(lbl, 0) + 1
            stats["label_distribution"] = label_counts

        return stats

    def list_graphs(self) -> List[Dict[str, str]]:
        """列出所有图谱"""
        return [
            {"graph_id": gid, "name": info["name"], "description": info.get("description", "")}
            for gid, info in self._meta.items()
        ]

    # ── NetworkX 特有能力 ────────────────────────

    def get_communities(self, graph_id: str) -> List[List[str]]:
        """社区检测（Louvain 算法）"""
        G = self._load_graph(graph_id)
        if G.number_of_nodes() == 0:
            return []
        # Louvain 需要无向图
        undirected = G.to_undirected()
        try:
            communities = nx.community.louvain_communities(undirected, seed=42)
            return [list(c) for c in communities]
        except Exception as e:
            logger.warning(f"社区检测失败: {e}")
            return []

    def get_key_entities(self, graph_id: str, top_n: int = 10) -> List[Dict[str, Any]]:
        """按度中心性返回关键实体"""
        G = self._load_graph(graph_id)
        if G.number_of_nodes() == 0:
            return []
        centrality = nx.degree_centrality(G)
        sorted_nodes = sorted(centrality.items(), key=lambda x: -x[1])[:top_n]
        results = []
        for name, score in sorted_nodes:
            data = G.nodes[name]
            results.append({
                "name": name,
                "label": data.get("label", "Entity"),
                "centrality": round(score, 3),
                "degree": G.degree(name),
                "properties": data.get("properties", {}),
            })
        return results

    def get_subgraph(self, graph_id: str, center_node: str, depth: int = 2) -> Dict[str, Any]:
        """以某节点为中心的子图（BFS 扩展）"""
        G = self._load_graph(graph_id)
        if not G.has_node(center_node):
            return {"nodes": [], "edges": []}

        # BFS 获取邻居
        visited = {center_node}
        frontier = [center_node]
        for _ in range(depth):
            next_frontier = []
            for node in frontier:
                for neighbor in G.predecessors(node):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        next_frontier.append(neighbor)
                for neighbor in G.successors(node):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        next_frontier.append(neighbor)
            frontier = next_frontier

        # 构建子图
        sub = G.subgraph(visited)
        nodes = []
        for n, data in sub.nodes(data=True):
            nodes.append({
                "uuid": data.get("uuid", ""),
                "name": str(n),
                "label": data.get("label", "Entity"),
                "properties": data.get("properties", {}),
            })
        edges = []
        for s, t, data in sub.edges(data=True):
            edges.append({
                "uuid": data.get("uuid", ""),
                "source": str(s),
                "target": str(t),
                "relation_type": data.get("relation_type", ""),
            })
        return {"nodes": nodes, "edges": edges}
