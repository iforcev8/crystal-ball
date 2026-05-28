"""
Crystal Ball — LadybugDB 图谱实现

基于 LadybugDB（嵌入式 Cypher 图数据库，MIT 许可）的 GraphProvider 实现。
零外部服务依赖，数据持久化到本地磁盘。
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any, Dict, List, Optional

from .provider import GraphEdge, GraphNode, GraphProvider
from ...settings import settings
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.graph.ladybug")


def _safe_parse_json(raw) -> dict:
    """Safely parse a JSON string, handling edge cases from DB storage.
    
    LadybugDB returns map literals like: {name: 贝因美, share: 15%}
    which is not valid JSON. We parse this Cypher-style format as a fallback.
    """
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        pass
    # Fallback: try replacing single quotes with double quotes
    try:
        return json.loads(raw.replace("'", '"'))
    except Exception:
        pass
    # Fallback: parse Cypher map literal format {key: value, key2: value2}
    try:
        s = raw.strip()
        if s.startswith("{") and s.endswith("}"):
            inner = s[1:-1].strip()
            if not inner:
                return {}
            result = {}
            # Split by ", " but be careful with values containing commas
            parts = inner.split(", ")
            for part in parts:
                colon_idx = part.find(": ")
                if colon_idx > 0:
                    key = part[:colon_idx].strip()
                    val = part[colon_idx + 2:].strip()
                    result[key] = val
            return result
    except Exception:
        pass
    return {}


class LadybugGraphProvider(GraphProvider):
    """LadybugDB 嵌入式图谱后端"""

    def __init__(self, db_dir: Optional[str] = None):
        import real_ladybug as lb

        self._lb = lb
        self._db_dir = db_dir or os.path.join(settings.upload_dir, "graph_db")
        os.makedirs(self._db_dir, exist_ok=True)

        # 元数据文件：记录图谱 → 数据库路径、本体等
        self._meta_path = os.path.join(self._db_dir, "graphs_meta.json")
        self._meta = self._load_meta()

        # 已打开的连接缓存
        self._connections: Dict[str, Any] = {}

    def _load_meta(self) -> Dict[str, Any]:
        if os.path.exists(self._meta_path):
            with open(self._meta_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _save_meta(self):
        with open(self._meta_path, "w", encoding="utf-8") as f:
            json.dump(self._meta, f, ensure_ascii=False, indent=2)

    def _get_conn(self, graph_id: str):
        """获取或创建图谱数据库连接"""
        if graph_id in self._connections:
            return self._connections[graph_id]

        graph_info = self._meta.get(graph_id)
        if not graph_info:
            raise ValueError(f"图谱不存在: {graph_id}")

        db_path = graph_info["db_path"]
        db = self._lb.Database(db_path)
        conn = self._lb.Connection(db)
        self._connections[graph_id] = conn
        return conn

    def create_graph(self, name: str, description: str = "") -> str:
        graph_id = f"cb_{uuid.uuid4().hex[:16]}"
        db_path = os.path.join(self._db_dir, f"{graph_id}.db")

        # 初始化数据库
        db = self._lb.Database(db_path)
        conn = self._lb.Connection(db)

        # 创建通用节点表和关系表
        conn.execute("""
            CREATE NODE TABLE IF NOT EXISTS Entity(
                uuid STRING PRIMARY KEY,
                name STRING,
                label STRING,
                properties STRING
            )
        """)
        conn.execute("""
            CREATE REL TABLE IF NOT EXISTS Relation(
                FROM Entity TO Entity,
                uuid STRING,
                relation_type STRING,
                properties STRING
            )
        """)

        self._connections[graph_id] = conn

        self._meta[graph_id] = {
            "name": name,
            "description": description,
            "db_path": db_path,
            "ontology": None,
        }
        self._save_meta()
        logger.info(f"创建图谱: {graph_id} ({name}) → {db_path}")
        return graph_id

    def set_ontology(self, graph_id: str, ontology: Dict[str, Any]) -> None:
        if graph_id not in self._meta:
            raise ValueError(f"图谱不存在: {graph_id}")
        self._meta[graph_id]["ontology"] = ontology
        self._save_meta()
        entity_count = len(ontology.get("entities", {}))
        relation_count = len(ontology.get("relations", {}))
        logger.info(f"设置本体: {entity_count} 实体类型, {relation_count} 关系类型")

    def add_episode(self, graph_id: str, text: str, source: str = "document") -> None:
        """
        向图谱注入文本 — 使用 LLM 提取实体和关系后写入 LadybugDB。

        与 Zep 不同，LadybugDB 不自带 NLP 抽取，需要自行通过 LLM 完成。
        """
        from ..nlp.llm import LLMClient

        conn = self._get_conn(graph_id)
        ontology = self._meta.get(graph_id, {}).get("ontology", {})

        entity_types = list(ontology.get("entities", {}).keys()) if ontology else []
        relation_types = list(ontology.get("relations", {}).keys()) if ontology else []

        # LLM 抽取实体和关系
        llm = LLMClient()
        prompt = f"""从以下文本中提取实体和关系。

{f'允许的实体类型: {", ".join(entity_types)}' if entity_types else '自动识别实体类型'}
{f'允许的关系类型: {", ".join(relation_types)}' if relation_types else '自动识别关系类型'}

文本:
{text}

返回 JSON:
{{
  "entities": [
    {{"name": "实体名称", "label": "实体类型", "properties": {{"key": "value"}}}}
  ],
  "relations": [
    {{"source": "源实体名称", "target": "目标实体名称", "type": "关系类型"}}
  ]
}}
"""
        try:
            extracted = llm.generate_json(prompt)
        except Exception as e:
            logger.warning(f"LLM 抽取失败: {e}")
            return

        # 写入实体节点（去重）
        name_to_uuid: Dict[str, str] = {}
        for entity in extracted.get("entities", []):
            name = entity.get("name", "").strip()
            if not name:
                continue
            # 检查是否已存在
            existing = conn.execute(
                "MATCH (e:Entity {name: $name}) RETURN e.uuid",
                parameters={"name": name},
            )
            rows = list(existing)
            if rows:
                name_to_uuid[name] = rows[0][0]
            else:
                e_uuid = uuid.uuid4().hex[:12]
                props = json.dumps(entity.get("properties", {}), ensure_ascii=False)
                conn.execute(
                    "CREATE (e:Entity {uuid: $uuid, name: $name, label: $label, properties: $props})",
                    parameters={
                        "uuid": e_uuid,
                        "name": name,
                        "label": entity.get("label", "Unknown"),
                        "props": props,
                    },
                )
                name_to_uuid[name] = e_uuid

        # 写入关系
        for rel in extracted.get("relations", []):
            src = rel.get("source", "").strip()
            tgt = rel.get("target", "").strip()
            rel_type = rel.get("type", "RELATED_TO")
            if src not in name_to_uuid or tgt not in name_to_uuid:
                continue
            r_uuid = uuid.uuid4().hex[:12]
            conn.execute(
                """
                MATCH (a:Entity {uuid: $src_uuid}), (b:Entity {uuid: $tgt_uuid})
                CREATE (a)-[:Relation {uuid: $uuid, relation_type: $rel_type, properties: $props}]->(b)
                """,
                parameters={
                    "src_uuid": name_to_uuid[src],
                    "tgt_uuid": name_to_uuid[tgt],
                    "uuid": r_uuid,
                    "rel_type": rel_type,
                    "props": "{}",
                },
            )

    def add_entities_from_table(
        self,
        graph_id: str,
        mapping: Dict[str, Any],
        rows: List[Dict[str, Any]],
    ) -> int:
        """
        从表格数据批量写入实体节点（路径B：Excel 表映射）。

        Args:
            graph_id: 图谱 ID
            mapping: LLM 生成的映射方案
                {
                    "entity_type": "Product",
                    "primary_key": "sku_id",
                    "columns": {"name": "产品名称", "price": "价格", ...}
                }
            rows: 表格数据行

        Returns:
            写入的实体数
        """
        conn = self._get_conn(graph_id)
        entity_type = mapping.get("entity_type", "Entity")
        pk_col = mapping.get("primary_key", "")
        col_map = mapping.get("columns", {})
        count = 0

        for row in rows:
            pk_value = str(row.get(pk_col, uuid.uuid4().hex[:8]))
            name = str(row.get(col_map.get("name", pk_col), pk_value))

            # 构建属性
            props = {}
            for col, desc in col_map.items():
                if col in row:
                    props[col] = row[col]

            e_uuid = uuid.uuid4().hex[:12]
            props_json = json.dumps(props, ensure_ascii=False, default=str)

            # 去重检查
            existing = conn.execute(
                "MATCH (e:Entity {name: $name, label: $label}) RETURN e.uuid",
                parameters={"name": name, "label": entity_type},
            )
            if list(existing):
                continue

            conn.execute(
                "CREATE (e:Entity {uuid: $uuid, name: $name, label: $label, properties: $props})",
                parameters={
                    "uuid": e_uuid,
                    "name": name,
                    "label": entity_type,
                    "props": props_json,
                },
            )
            count += 1

        logger.info(f"从表格写入 {count} 个 {entity_type} 实体")
        return count

    def add_relations_from_table(
        self,
        graph_id: str,
        relations: List[Dict[str, str]],
    ) -> int:
        """
        从映射结果批量写入关系。

        Args:
            relations: [{"source": "名称", "target": "名称", "type": "关系类型"}, ...]
        """
        conn = self._get_conn(graph_id)
        count = 0
        for rel in relations:
            src_name = rel.get("source", "")
            tgt_name = rel.get("target", "")
            rel_type = rel.get("type", "RELATED_TO")

            result = conn.execute(
                """
                MATCH (a:Entity {name: $src}), (b:Entity {name: $tgt})
                RETURN a.uuid, b.uuid
                """,
                parameters={"src": src_name, "tgt": tgt_name},
            )
            rows = list(result)
            if not rows:
                continue

            r_uuid = uuid.uuid4().hex[:12]
            conn.execute(
                """
                MATCH (a:Entity {name: $src}), (b:Entity {name: $tgt})
                CREATE (a)-[:Relation {uuid: $uuid, relation_type: $rel_type, properties: $props}]->(b)
                """,
                parameters={
                    "src": src_name,
                    "tgt": tgt_name,
                    "uuid": r_uuid,
                    "rel_type": rel_type,
                    "props": "{}",
                },
            )
            count += 1

        logger.info(f"写入 {count} 条关系")
        return count

    def search(self, graph_id: str, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """基于名称/标签模糊搜索"""
        conn = self._get_conn(graph_id)
        result = conn.execute(
            """
            MATCH (e:Entity)
            WHERE e.name CONTAINS $query OR e.label CONTAINS $query
            RETURN e.uuid, e.name, e.label, e.properties
            LIMIT $limit
            """,
            parameters={"query": query, "limit": limit},
        )
        return [
            {
                "uuid": row[0],
                "name": row[1],
                "label": row[2],
                "properties": _safe_parse_json(row[3]),
            }
            for row in result
        ]

    def get_nodes(self, graph_id: str) -> List[GraphNode]:
        conn = self._get_conn(graph_id)
        result = conn.execute("MATCH (e:Entity) RETURN e.uuid, e.name, e.label, e.properties")
        nodes = []
        for row in result:
            props = _safe_parse_json(row[3])
            nodes.append(GraphNode(
                uuid=row[0],
                name=row[1],
                labels=[row[2]] if row[2] else [],
                properties=props,
            ))
        return nodes

    def get_edges(self, graph_id: str) -> List[GraphEdge]:
        conn = self._get_conn(graph_id)
        result = conn.execute("""
            MATCH (a:Entity)-[r:Relation]->(b:Entity)
            RETURN r.uuid, a.uuid, b.uuid, r.relation_type, r.properties
        """)
        edges = []
        for row in result:
            props = _safe_parse_json(row[4])
            edges.append(GraphEdge(
                uuid=row[0] or "",
                source_uuid=row[1],
                target_uuid=row[2],
                relation_type=row[3] or "RELATED_TO",
                properties=props,
            ))
        return edges

    def get_stats(self, graph_id: str) -> Dict[str, Any]:
        conn = self._get_conn(graph_id)

        node_result = conn.execute("MATCH (e:Entity) RETURN count(e)")
        node_count = list(node_result)[0][0]

        edge_result = conn.execute("MATCH ()-[r:Relation]->() RETURN count(r)")
        edge_count = list(edge_result)[0][0]

        label_result = conn.execute("MATCH (e:Entity) RETURN e.label, count(e)")
        label_distribution = {row[0]: row[1] for row in label_result if row[0]}

        return {
            "graph_id": graph_id,
            "node_count": node_count,
            "edge_count": edge_count,
            "label_distribution": label_distribution,
        }

    def query_cypher(self, graph_id: str, cypher: str, parameters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """直接执行 Cypher 查询（高级用法）"""
        conn = self._get_conn(graph_id)
        result = conn.execute(cypher, parameters=parameters or {})
        return [dict(row) for row in result.rows_as_dict()]

    def list_graphs(self) -> List[Dict[str, str]]:
        """列出所有图谱"""
        return [
            {"graph_id": gid, "name": info["name"], "description": info.get("description", "")}
            for gid, info in self._meta.items()
        ]
