"""
Crystal Ball — 表格→实体映射器

使用 LLM 分析表格结构，自动生成实体映射方案，
将表格数据行转化为知识图谱实体和关系。
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from ..nlp.llm import LLMClient
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.data.table_mapper")


class TableMapper:
    """LLM 驱动的表格→实体映射"""

    def __init__(self, llm: Optional[LLMClient] = None):
        self._llm = llm or LLMClient()

    def analyze_table(
        self,
        columns: List[Dict[str, str]],
        preview: List[Dict[str, Any]],
        domain_hint: str = "",
    ) -> Dict[str, Any]:
        """
        分析表格结构，返回实体映射建议。

        Args:
            columns: [{"name": "sku_id", "dtype": "string", "sample": "SKU-001, SKU-002"}]
            preview: 前几行数据
            domain_hint: 领域提示（如 "电商"、"母婴"）

        Returns:
            {
                "entity_mappings": [
                    {
                        "entity_type": "Product",
                        "description": "商品实体",
                        "primary_key": "sku_id",
                        "columns": {"sku_id": "唯一标识", "name": "名称", "price": "价格"}
                    }
                ],
                "relation_suggestions": [
                    {"source_type": "Product", "target_type": "Category", "relation": "BELONGS_TO", "key_columns": ["category"]}
                ],
                "ontology": {
                    "entities": {"Product": {"description": "..."}},
                    "relations": {"BELONGS_TO": {"description": "..."}}
                }
            }
        """
        col_desc = "\n".join(
            f"  - {c['name']} ({c['dtype']}): 样本值 [{c.get('sample', '')}]"
            for c in columns
        )
        preview_str = json.dumps(preview[:5], ensure_ascii=False, indent=2, default=str)

        prompt = f"""你是一个知识图谱设计专家。分析以下表格结构和样本数据，设计实体映射方案。

{'领域: ' + domain_hint if domain_hint else ''}

列信息:
{col_desc}

样本数据 (前5行):
{preview_str}

请返回 JSON:
{{
  "entity_mappings": [
    {{
      "entity_type": "实体类型名(英文)",
      "description": "中文描述",
      "primary_key": "主键列名",
      "columns": {{
        "列名": "该列代表的语义"
      }}
    }}
  ],
  "relation_suggestions": [
    {{
      "source_type": "源实体类型",
      "target_type": "目标实体类型",
      "relation": "关系类型名(英文大写)",
      "description": "中文描述",
      "key_columns": ["关联列"]
    }}
  ],
  "ontology": {{
    "entities": {{
      "TypeName": {{"description": "中文描述"}}
    }},
    "relations": {{
      "RELATION_NAME": {{"description": "中文描述"}}
    }}
  }}
}}

要求:
1. 一张表可能包含多种实体（如订单表可提取 Order、Customer、Product）
2. 尽量从列名和数据推断隐含的关系（如 category 列暗示 BELONGS_TO）
3. 主键选有唯一性的列
4. entity_type 和 relation 用英文，description 用中文
"""
        return self._llm.generate_json(prompt)

    def generate_relations_from_tables(
        self,
        tables: List[Dict[str, Any]],
        domain_hint: str = "",
    ) -> List[Dict[str, str]]:
        """
        跨表关系推断 — 当上传多张表时，推断表间关系。

        Args:
            tables: [{"name": "orders", "columns": [...], "preview": [...]}, ...]

        Returns:
            [{"source": "实体A名", "target": "实体B名", "type": "关系类型"}, ...]
        """
        table_summaries = []
        for t in tables:
            cols = ", ".join(c["name"] for c in t.get("columns", []))
            table_summaries.append(f"表 {t['name']}: 列 [{cols}]")

        prompt = f"""你是一个知识图谱设计专家。以下是多张表的列信息，请推断表间可能的关系。

{'领域: ' + domain_hint if domain_hint else ''}

{chr(10).join(table_summaries)}

请返回 JSON:
{{
  "cross_table_relations": [
    {{
      "source_table": "表名",
      "source_column": "列名",
      "target_table": "表名",
      "target_column": "列名",
      "relation_type": "关系类型(英文大写)",
      "description": "中文描述"
    }}
  ]
}}
"""
        result = self._llm.generate_json(prompt)
        return result.get("cross_table_relations", [])

    def map_rows_to_entities(
        self,
        rows: List[Dict[str, Any]],
        mapping: Dict[str, Any],
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, str]]]:
        """
        根据映射方案将数据行转换为实体和关系。

        Args:
            rows: 数据行
            mapping: analyze_table() 返回的映射方案

        Returns:
            (entities, relations) — 可直接传给 LadybugGraphProvider
        """
        entities = []
        relations = []

        for entity_mapping in mapping.get("entity_mappings", []):
            entity_type = entity_mapping["entity_type"]
            pk_col = entity_mapping.get("primary_key", "")
            col_map = entity_mapping.get("columns", {})

            for row in rows:
                pk_value = str(row.get(pk_col, ""))
                if not pk_value:
                    continue

                # 取名称（优先用 name 列，否则用主键值）
                name_col = None
                for c in ("name", "名称", "title", "标题"):
                    if c in col_map:
                        name_col = c
                        break
                name = str(row.get(name_col, pk_value)) if name_col else pk_value

                props = {}
                for col in col_map:
                    if col in row:
                        props[col] = row[col]

                entities.append({
                    "name": name,
                    "label": entity_type,
                    "properties": props,
                })

        # 从 relation_suggestions 生成关系
        for rel_sug in mapping.get("relation_suggestions", []):
            src_type = rel_sug.get("source_type", "")
            tgt_type = rel_sug.get("target_type", "")
            rel_type = rel_sug.get("relation", "RELATED_TO")
            key_cols = rel_sug.get("key_columns", [])

            if not key_cols:
                continue

            # 通过 key_column 值建立关系
            key_col = key_cols[0]
            seen_targets = set()

            for row in rows:
                tgt_value = str(row.get(key_col, "")).strip()
                if not tgt_value or tgt_value in seen_targets:
                    continue
                seen_targets.add(tgt_value)

                # 创建目标实体
                entities.append({
                    "name": tgt_value,
                    "label": tgt_type,
                    "properties": {},
                })

            # 建立关系
            for row in rows:
                pk_col = mapping["entity_mappings"][0].get("primary_key", "")
                src_name = str(row.get(pk_col, ""))
                tgt_value = str(row.get(key_col, "")).strip()
                if src_name and tgt_value:
                    relations.append({
                        "source": src_name,
                        "target": tgt_value,
                        "type": rel_type,
                    })

        return entities, relations
