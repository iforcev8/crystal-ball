"""
Crystal Ball — 图谱抽象层

定义 GraphProvider 接口，允许不同后端实现（Zep、Neo4j 等）。
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class GraphNode:
    uuid: str = ""
    name: str = ""
    labels: List[str] = field(default_factory=list)
    properties: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "uuid": self.uuid,
            "name": self.name,
            "labels": self.labels,
            **self.properties,
        }


@dataclass
class GraphEdge:
    uuid: str = ""
    source_uuid: str = ""
    target_uuid: str = ""
    relation_type: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "uuid": self.uuid,
            "source_uuid": self.source_uuid,
            "target_uuid": self.target_uuid,
            "relation_type": self.relation_type,
            **self.properties,
        }


class GraphProvider(ABC):
    """图谱存储后端抽象接口"""

    @abstractmethod
    def create_graph(self, name: str, description: str = "") -> str:
        """创建图谱，返回 graph_id"""
        ...

    @abstractmethod
    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> None:
        """设置本体定义"""
        ...

    @abstractmethod
    def add_episode(self, graph_id: str, text: str, source: str = "document") -> None:
        """向图谱注入一段文本（episode），由后端自动抽取实体/关系"""
        ...

    @abstractmethod
    def search(self, graph_id: str, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """语义搜索图谱"""
        ...

    @abstractmethod
    def get_nodes(self, graph_id: str) -> List[GraphNode]:
        """获取所有节点"""
        ...

    @abstractmethod
    def get_edges(self, graph_id: str) -> List[GraphEdge]:
        """获取所有边"""
        ...

    @abstractmethod
    def get_stats(self, graph_id: str) -> Dict[str, Any]:
        """获取图谱统计信息"""
        ...
