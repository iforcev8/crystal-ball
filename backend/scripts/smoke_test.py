"""
Crystal Ball — 端到端冒烟测试

不依赖外部 LLM API，使用 mock 验证所有核心管线的稳定性：
  1. 表格文件上传 + 解析
  2. 文档文件上传 + 解析
  3. 图谱构建（LadybugDB 写入/读取）
  4. 配置中心读写
  5. 引擎列表
  6. 趋势预测（需 LLM，可选跳过）

运行:
    cd crystal-ball
    source .venv/bin/activate
    python -m backend.scripts.smoke_test
"""

import io
import json
import os
import sys
import tempfile

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from backend.main import create_app


def run_tests():
    app = create_app()
    client = app.test_client()
    results = []

    def check(name, response, expect_status=200, expect_success=True):
        passed = response.status_code == expect_status
        data = None
        try:
            data = response.get_json()
            if expect_success and data:
                passed = passed and data.get("success", False)
        except Exception:
            pass
        status = "✓" if passed else "✗"
        results.append((name, passed, response.status_code, data))
        print(f"  {status} {name} (HTTP {response.status_code})")
        if not passed and data:
            err = data.get("error", "")[:100] if data else ""
            print(f"    → {err}")
        return passed, data

    print("\n" + "=" * 60)
    print("Crystal Ball — 冒烟测试")
    print("=" * 60 + "\n")

    # ── 1. Health Check ──
    print("[1] 基础接口")
    check("GET /health", client.get("/health"), expect_success=False)  # no "success" key in health

    # ── 2. 配置中心 ──
    print("\n[2] 配置中心")
    check("GET /config", client.get("/api/v1/config/"))
    check("PUT /config/llm", client.put(
        "/api/v1/config/llm",
        json={"base_url": "https://api.test.com/v1", "model_name": "test-model"},
    ))
    # 验证更新生效
    _, data = check("GET /config after update", client.get("/api/v1/config/"))
    if data:
        assert data["data"]["llm"]["base_url"] == "https://api.test.com/v1"
        assert data["data"]["llm"]["model_name"] == "test-model"

    # ── 3. 引擎列表 ──
    print("\n[3] 仿真引擎")
    _, data = check("GET /runs/engines", client.get("/api/v1/runs/engines"))
    if data:
        engines = data["data"]
        assert "general" in engines
        assert "forecast" in engines
        print(f"    → 可用引擎: {list(engines.keys())}")

    # ── 4. 表格文件上传 ──
    print("\n[4] 表格文件上传")
    # 创建一个小 CSV
    csv_content = "sku_id,name,price,category\nSKU001,商品A,29.9,食品\nSKU002,商品B,59.0,日用\nSKU003,商品C,15.5,食品\n"
    _, data = check("POST /datasources/upload (CSV)", client.post(
        "/api/v1/datasources/upload",
        data={
            "file": (io.BytesIO(csv_content.encode()), "test_products.csv"),
            "skip_mapping": "true",  # 跳过 LLM 映射，不依赖 API
        },
        content_type="multipart/form-data",
    ))
    file_id = None
    if data and data.get("data"):
        file_id = data["data"]["file_id"]
        info = data["data"]["table_info"]
        print(f"    → file_id={file_id}, rows={info['row_count']}, cols={len(info['columns'])}")
        assert info["row_count"] == 3
        assert len(info["columns"]) == 4

    # 预览
    if file_id:
        check(f"GET /datasources/preview/{file_id}", client.get(f"/api/v1/datasources/preview/{file_id}"))

    # ── 5. 文档文件上传 ──
    print("\n[5] 文档文件上传")
    doc_content = """# 2024年母婴市场分析报告

## 市场概况
2024年中国母婴市场规模达到4.2万亿元，同比增长8.5%。
核心驱动力包括：消费升级、三胎政策、线上渠道渗透率提升。

## 主要品牌
- 贝因美：奶粉市场份额15%
- 好孩子：婴儿车市场份额22%
- 帮宝适：纸尿裤市场份额18%

## 渠道分布
线上渠道占比从2022年的35%提升至2024年的48%。
京东、天猫、拼多多为主要平台。
"""
    _, data = check("POST /datasources/upload-doc (MD, no auto graph)", client.post(
        "/api/v1/datasources/upload-doc",
        data={
            "file": (io.BytesIO(doc_content.encode()), "market_report.md"),
            "auto_graph": "false",  # 不触发 LLM，仅测试上传解析
        },
        content_type="multipart/form-data",
    ))
    doc_id = None
    if data and data.get("data"):
        doc_id = data["data"]["file_id"]
        print(f"    → doc_id={doc_id}, text_length={data['data']['text_length']}")
        assert data["data"]["text_length"] > 100

    # 文档预览
    if doc_id:
        _, data = check(f"GET /datasources/preview-doc/{doc_id}", client.get(f"/api/v1/datasources/preview-doc/{doc_id}"))
        if data and data.get("data"):
            assert data["data"]["text_length"] > 100
            assert "母婴" in data["data"]["text"]

    # ── 5b. 删除数据源 ──
    print("\n[5b] 删除数据源")
    if file_id:
        check(f"DELETE /datasources/delete/{file_id}", client.delete(f"/api/v1/datasources/delete/{file_id}"))
        # 验证已删除
        resp = client.get(f"/api/v1/datasources/preview/{file_id}")
        assert resp.status_code == 404, "删除后仍可访问"
        print("  ✓ 表格删除后不可访问")
        results.append(("表格删除验证", True, 404, None))

    if doc_id:
        check(f"DELETE /datasources/delete/{doc_id}", client.delete(f"/api/v1/datasources/delete/{doc_id}"))
        resp = client.get(f"/api/v1/datasources/preview-doc/{doc_id}")
        assert resp.status_code == 404, "删除后仍可访问"
        print("  ✓ 文档删除后不可访问")
        results.append(("文档删除验证", True, 404, None))

    # ── 6. 图谱构建（直接测 LadybugDB，不经过 LLM） ──
    print("\n[6] LadybugDB 图谱写入/读取")
    try:
        from backend.core.graph.ladybug_provider import LadybugGraphProvider

        provider = LadybugGraphProvider(
            db_dir=os.path.join(tempfile.mkdtemp(), "test_graph_db")
        )

        # 创建图谱
        graph_id = provider.create_graph(name="测试图谱", description="冒烟测试")
        print(f"  ✓ 创建图谱: {graph_id}")

        # 设置本体
        ontology = {
            "entities": {"Brand": {"description": "品牌"}, "Category": {"description": "品类"}},
            "relations": {"BELONGS_TO": {"description": "属于"}},
        }
        provider.set_ontology(graph_id, ontology)
        print("  ✓ 设置本体")

        # 手动写入实体（绕过 LLM）
        from backend.core.graph.provider import GraphNode
        provider.add_entities_from_table(
            graph_id=graph_id,
            mapping={
                "entity_type": "Brand",
                "primary_key": "name",
                "columns": {"name": "品牌名", "share": "市场份额"},
            },
            rows=[
                {"name": "贝因美", "share": "15%"},
                {"name": "好孩子", "share": "22%"},
                {"name": "帮宝适", "share": "18%"},
            ],
        )
        print("  ✓ 写入 3 个实体")

        # 读取
        nodes = provider.get_nodes(graph_id)
        print(f"  ✓ 读取节点: {len(nodes)} 个")
        assert len(nodes) == 3, f"期望 3 个节点，实际 {len(nodes)}"

        # 统计
        stats = provider.get_stats(graph_id)
        print(f"  ✓ 图谱统计: {stats}")
        assert stats["node_count"] == 3

        # 列出图谱
        graphs = provider.list_graphs()
        assert len(graphs) >= 1
        print(f"  ✓ 列出图谱: {len(graphs)} 个")

        results.append(("LadybugDB CRUD", True, 0, None))
    except Exception as e:
        print(f"  ✗ LadybugDB 测试失败: {e}")
        import traceback
        traceback.print_exc()
        results.append(("LadybugDB CRUD", False, 0, str(e)))

    # ── 7. 图谱 API（通过 HTTP） ──
    print("\n[7] 图谱列表 API")
    check("GET /datasources/graphs", client.get("/api/v1/datasources/graphs"))

    # ── 汇总 ──
    print("\n" + "=" * 60)
    passed = sum(1 for _, p, *_ in results if p)
    total = len(results)
    print(f"结果: {passed}/{total} 通过")
    if passed < total:
        print("\n失败项:")
        for name, p, status, data in results:
            if not p:
                print(f"  ✗ {name}")
    print("=" * 60 + "\n")

    return passed == total


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
