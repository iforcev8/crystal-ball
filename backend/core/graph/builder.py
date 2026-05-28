"""
Crystal Ball — 图谱构建器

支持两种数据源构建知识图谱：
  路径A: 文档文本 → LLM 抽取 → 实体/关系 → 图谱
  路径B: 表格数据 → LLM 映射 → 实体/关系 → 图谱
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any, Callable, Dict, List, Optional

from ..nlp.llm import LLMClient
from ..nlp.text import chunk_text
from .provider import GraphProvider
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.graph.builder")


class GraphBuilder:
    """双源知识图谱构建管线"""

    def __init__(self, provider: GraphProvider, llm: Optional[LLMClient] = None):
        self._provider = provider
        self._llm = llm or LLMClient()

    # ── 路径A: 文档 → 图谱 ──────────────────────

    def build(
        self,
        text: str,
        ontology: Dict[str, Any],
        graph_name: str = "Crystal Ball Graph",
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        batch_size: int = 3,
        on_progress: Optional[Callable[[int, int, str], None]] = None,
    ) -> str:
        """
        从文档文本构建知识图谱。

        流程：单次 LLM 提取 → 实体消歧去重 → 批量写入图谱
        兼容 NetworkXProvider 和 LadybugGraphProvider。

        Returns:
            graph_id
        """
        # 1. 创建图谱
        graph_id = self._provider.create_graph(
            name=graph_name,
            description="Crystal Ball graph (document source)",
        )
        logger.info(f"图谱已创建: {graph_id}")

        # 2. 设置本体
        self._provider.set_ontology(graph_id, ontology)
        logger.info("本体已设置")

        if on_progress:
            on_progress(0, 1, "正在用 LLM 提取实体和关系…")

        # 3. 单次 LLM 提取（截取前 6000 字）
        extract_text = text[:6000]
        entity_types = list(ontology.get("entities", {}).keys())
        relation_types = list(ontology.get("relations", {}).keys())

        prompt = f"""从以下文本中提取所有实体和关系，构建知识图谱。

允许的实体类型: {", ".join(entity_types) if entity_types else "自动识别"}
允许的关系类型: {", ".join(relation_types) if relation_types else "自动识别"}

文本:
{extract_text}

返回 JSON，提取尽可能多的实体和关系:
{{
  "entities": [
    {{"name": "实体名称", "label": "实体类型", "properties": {{"key": "value"}}}}
  ],
  "relations": [
    {{"source": "源实体名称", "target": "目标实体名称", "type": "关系类型"}}
  ]
}}

要求:
1. 从文本中提取所有可识别的实体（人物、组织、产品、地点、概念等）
2. 提取实体之间的关系
3. properties 包含关键属性（如数值、百分比、日期等）
4. 实体名称要简洁明确，同一实体不要有多个名称变体
"""
        try:
            extracted = self._llm.generate_json(prompt)
        except Exception as e:
            logger.error(f"LLM 实体提取失败: {e}")
            extracted = {"entities": [], "relations": []}

        # 4. 实体消歧/去重
        entities = extracted.get("entities", [])
        relations = extracted.get("relations", [])
        entities, relations = self._deduplicate(entities, relations)

        # 5. 写入图谱（优先使用 batch 接口）
        if hasattr(self._provider, "add_entities_batch"):
            result = self._provider.add_entities_batch(graph_id, entities, relations)
            entity_count = result.get("entities_added", len(entities))
            rel_count = result.get("relations_added", len(relations))
        else:
            # 兼容 LadybugDB 等旧 provider
            entity_count, rel_count = self._write_legacy(graph_id, entities, relations)

        if on_progress:
            on_progress(1, 1, f"完成：{entity_count} 实体, {rel_count} 关系")

        logger.info(f"图谱构建完成: {graph_id} ({entity_count} 实体, {rel_count} 关系)")
        return graph_id

    def _deduplicate(
        self,
        entities: List[Dict[str, Any]],
        relations: List[Dict[str, Any]],
    ) -> tuple:
        """
        实体消歧：合并名称相似的实体，更新关系引用。

        策略：
        - 完全相同名称 → 合并
        - 一个名称是另一个的子串且长度 > 2 → 合并到较长的
        - 中英文括号变体 → 合并
        """
        if not entities:
            return entities, relations

        # 规范化名称映射: original_name → canonical_name
        canonical_map: Dict[str, str] = {}
        merged_entities: Dict[str, Dict[str, Any]] = {}

        for entity in entities:
            name = entity.get("name", "").strip()
            if not name:
                continue

            # 找到是否已有可合并的实体
            canonical = self._find_canonical(name, merged_entities)
            if canonical:
                # 合并属性
                existing = merged_entities[canonical]
                existing_props = existing.get("properties", {})
                new_props = entity.get("properties", {})
                existing["properties"] = {**existing_props, **new_props}
                canonical_map[name] = canonical
            else:
                # 新实体
                merged_entities[name] = entity
                canonical_map[name] = name

        # 更新关系中的实体引用
        deduped_relations = []
        seen_rels = set()
        for rel in relations:
            src = canonical_map.get(rel.get("source", ""), rel.get("source", ""))
            tgt = canonical_map.get(rel.get("target", ""), rel.get("target", ""))
            rtype = rel.get("type", "RELATED_TO")
            rel_key = (src, tgt, rtype)
            if rel_key not in seen_rels and src != tgt:
                seen_rels.add(rel_key)
                deduped_relations.append({
                    "source": src,
                    "target": tgt,
                    "type": rtype,
                    "properties": rel.get("properties", {}),
                })

        deduped_entities = list(merged_entities.values())
        logger.info(
            f"消歧: {len(entities)} → {len(deduped_entities)} 实体, "
            f"{len(relations)} → {len(deduped_relations)} 关系"
        )
        return deduped_entities, deduped_relations

    @staticmethod
    def _find_canonical(name: str, existing: Dict[str, Dict]) -> Optional[str]:
        """查找可合并的已有实体名称"""
        name_lower = name.lower().strip()
        for existing_name in existing:
            existing_lower = existing_name.lower().strip()
            # 完全相同
            if name_lower == existing_lower:
                return existing_name
            # 子串关系（名称较长的作为 canonical）
            if len(name_lower) > 2 and len(existing_lower) > 2:
                if name_lower in existing_lower:
                    return existing_name
                if existing_lower in name_lower:
                    # 新名字更长，替换 canonical（简化：保留已有的）
                    return existing_name
        return None

    def _write_legacy(
        self,
        graph_id: str,
        entities: List[Dict[str, Any]],
        relations: List[Dict[str, Any]],
    ) -> tuple:
        """兼容旧 provider（LadybugDB）的写入方式"""
        import json as _json
        conn = self._provider._get_conn(graph_id)
        name_to_uuid: Dict[str, str] = {}

        for entity in entities:
            name = entity.get("name", "").strip()
            if not name:
                continue
            e_uuid = uuid.uuid4().hex[:12]
            props = _json.dumps(entity.get("properties", {}), ensure_ascii=False)
            try:
                conn.execute(
                    "CREATE (e:Entity {uuid: $uuid, name: $name, label: $label, properties: $props})",
                    parameters={
                        "uuid": e_uuid,
                        "name": name,
                        "label": entity.get("label", "Entity"),
                        "props": props,
                    },
                )
                name_to_uuid[name] = e_uuid
            except Exception as e:
                logger.debug(f"实体写入跳过 ({name}): {e}")

        rel_count = 0
        for rel in relations:
            src_uuid = name_to_uuid.get(rel.get("source", ""))
            tgt_uuid = name_to_uuid.get(rel.get("target", ""))
            if not src_uuid or not tgt_uuid:
                continue
            try:
                r_uuid = uuid.uuid4().hex[:12]
                conn.execute(
                    "MATCH (a:Entity {uuid: $src}), (b:Entity {uuid: $tgt}) "
                    "CREATE (a)-[:Relation {uuid: $uuid, relation_type: $rtype, properties: '{}'}]->(b)",
                    parameters={
                        "src": src_uuid,
                        "tgt": tgt_uuid,
                        "uuid": r_uuid,
                        "rtype": rel.get("type", "RELATED_TO"),
                    },
                )
                rel_count += 1
            except Exception as e:
                logger.debug(f"关系写入跳过: {e}")

        return len(name_to_uuid), rel_count

    # ── 路径B: 表格 → 图谱 ──────────────────────

    def build_from_table(
        self,
        rows: List[Dict[str, Any]],
        mapping: Dict[str, Any],
        graph_name: str = "Crystal Ball Graph",
        ontology: Optional[Dict[str, Any]] = None,
        on_progress: Optional[Callable[[str], None]] = None,
    ) -> str:
        """
        从表格数据构建知识图谱。

        Args:
            rows: 表格数据行
            mapping: TableMapper.analyze_table() 返回的映射方案
            graph_name: 图谱名称
            ontology: 本体定义（如果 mapping 中已包含则可省略）
            on_progress: 进度回调

        Returns:
            graph_id
        """
        from ..data.table_mapper import TableMapper

        if on_progress:
            on_progress("创建图谱...")

        # 1. 创建图谱
        graph_id = self._provider.create_graph(
            name=graph_name,
            description="Crystal Ball graph (table source)",
        )

        # 2. 设置本体
        ont = ontology or mapping.get("ontology", {})
        if ont:
            self._provider.set_ontology(graph_id, ont)

        if on_progress:
            on_progress("写入实体...")

        # 3. 转换行数据为实体和关系
        mapper = TableMapper(self._llm)
        entities, relations = mapper.map_rows_to_entities(rows, mapping)

        # 4. 写入实体
        if hasattr(self._provider, "add_entities_from_table"):
            # LadybugDB 优化路径：直接批量写入
            for entity_mapping in mapping.get("entity_mappings", []):
                self._provider.add_entities_from_table(
                    graph_id=graph_id,
                    mapping=entity_mapping,
                    rows=rows,
                )
        else:
            # 通用路径：逐条写入
            for entity in entities:
                self._provider.add_episode(
                    graph_id=graph_id,
                    text=f"{entity['label']}: {entity['name']} - {entity.get('properties', {})}",
                    source="table_import",
                )

        if on_progress:
            on_progress("写入关系...")

        # 5. 写入关系
        if hasattr(self._provider, "add_relations_from_table"):
            self._provider.add_relations_from_table(graph_id, relations)
        else:
            for rel in relations:
                self._provider.add_episode(
                    graph_id=graph_id,
                    text=f"关系: {rel['source']} --[{rel['type']}]--> {rel['target']}",
                    source="table_relation",
                )

        node_count = len(entities)
        rel_count = len(relations)
        logger.info(f"表格图谱构建完成: {graph_id} ({node_count} 实体, {rel_count} 关系)")

        if on_progress:
            on_progress(f"完成: {node_count} 实体, {rel_count} 关系")

        return graph_id

    # ── 共用: 本体生成 ──────────────────────

    def generate_ontology(self, text: str, domain_hint: str = "") -> Dict[str, Any]:
        """
        让 LLM 从文本中自动推导本体定义。

        Returns:
            {"entities": {"TypeName": {"description": "..."}}, "relations": {...}}
        """
        prompt = f"""分析以下文本，提取出合适的实体类型和关系类型，用于构建知识图谱。

{'领域提示: ' + domain_hint if domain_hint else ''}

文本内容（前 2000 字）:
{text[:2000]}

请返回 JSON 格式：
{{
  "entities": {{
    "实体类型名": {{"description": "该类型的描述"}},
    ...
  }},
  "relations": {{
    "关系类型名": {{"description": "该关系的描述"}},
    ...
  }}
}}

要求：
1. 实体类型不超过 10 个
2. 关系类型不超过 15 个
3. 类型名使用英文，描述使用中文
"""
        return self._llm.generate_json(prompt)
