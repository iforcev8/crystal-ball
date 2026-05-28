"""
Crystal Ball — 仿真运行 API

管理仿真生命周期（创建、启动、状态、取消、结果）。
支持多引擎: general (LLM Agent-Based), forecast (LLM 趋势预测)
"""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from ...core.simulation.engine import RunConfig
from ...core.simulation.general_engine import get_general_engine
from ...core.simulation.forecaster import get_forecaster
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.api.runs")
runs_bp = Blueprint("runs", __name__)

# 可用引擎列表
AVAILABLE_ENGINES = {
    "general": {
        "name": "LLM Agent-Based 仿真",
        "description": "多 Agent 协作仿真，每个实体独立决策，支持事件驱动的连锁反应。适合供应链、市场竞争等复杂博弈场景。",
        "supports_agents": True,
        "max_rounds": 50,
    },
    "forecast": {
        "name": "LLM 趋势预测",
        "description": "轻量级 LLM 直接预测 KPI 走势，无需多 Agent。适合快速 What-if 分析和趋势判断。",
        "supports_agents": False,
        "max_rounds": 30,
    },
}


def _engine():
    return get_general_engine()


@runs_bp.route("/engines", methods=["GET"])
def list_engines():
    """列出可用仿真引擎"""
    return jsonify({"success": True, "data": AVAILABLE_ENGINES})


@runs_bp.route("/", methods=["POST"])
def create_run():
    """
    创建仿真实例

    请求体:
    {
        "engine_type": "general" | "forecast",
        "graph_id": "cb_xxxx",
        "scenario_description": "...",
        "max_rounds": 10,
        "agent_count": 50,
        "extra": {}
    }
    """
    data = request.get_json() or {}
    engine_type = data.get("engine_type", "general")

    if engine_type not in AVAILABLE_ENGINES:
        return jsonify({
            "success": False,
            "error": f"不支持的引擎: {engine_type}，可选: {list(AVAILABLE_ENGINES.keys())}",
        }), 400

    config = RunConfig(
        engine_type=engine_type,
        graph_id=data.get("graph_id", ""),
        scenario_description=data.get("scenario_description", ""),
        max_rounds=data.get("max_rounds", 10),
        agent_count=data.get("agent_count", 50),
        extra=data.get("extra", {}),
    )

    try:
        state = _engine().create_run(config)
        return jsonify({"success": True, "data": state.to_dict()}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400


@runs_bp.route("/<run_id>/start", methods=["POST"])
def start_run(run_id: str):
    """启动仿真"""
    try:
        _engine().start(run_id)
        state = _engine().get_status(run_id)
        return jsonify({"success": True, "data": state.to_dict()})
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404


@runs_bp.route("/<run_id>/status", methods=["GET"])
def get_run_status(run_id: str):
    """查询仿真状态"""
    try:
        state = _engine().get_status(run_id)
        return jsonify({"success": True, "data": state.to_dict()})
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404


@runs_bp.route("/<run_id>/cancel", methods=["POST"])
def cancel_run(run_id: str):
    """取消仿真"""
    try:
        _engine().cancel(run_id)
        return jsonify({"success": True, "message": "已取消"})
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404


@runs_bp.route("/<run_id>/result", methods=["GET"])
def get_run_result(run_id: str):
    """获取仿真结果"""
    try:
        result = _engine().get_results(run_id)
        return jsonify({"success": True, "data": result})
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404


@runs_bp.route("/forecast", methods=["POST"])
def run_forecast():
    """
    LLM 趋势预测（轻量级，不使用多 Agent）

    请求体:
    {
        "scenario_description": "场景描述文本",
        "variables": {"var_key": value, ...},
        "variable_defs": [{key, label, type, ...}],
        "data_profile": {...},
        "business_summary": "...",
        "kpi_columns": ["GMV", "订单数"],
        "max_rounds": 10
    }
    """
    data = request.get_json() or {}

    scenario_description = data.get("scenario_description", "")
    if not scenario_description:
        return jsonify({"success": False, "error": "缺少 scenario_description"}), 400

    try:
        forecaster = get_forecaster()
        result = forecaster.forecast(
            scenario_description=scenario_description,
            variables=data.get("variables", {}),
            variable_defs=data.get("variable_defs", []),
            data_profile=data.get("data_profile"),
            business_summary=data.get("business_summary", ""),
            kpi_columns=data.get("kpi_columns"),
            max_rounds=data.get("max_rounds", 10),
            graph_id=data.get("graph_id", ""),
        )
        return jsonify({"success": True, "data": result})
    except Exception as e:
        logger.error(f"预测失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@runs_bp.route("/generate-variables", methods=["POST"])
def generate_variables():
    """
    LLM 根据场景描述 + 图谱知识动态生成 What-if 变量定义。
    当没有 Profile factors 时使用。

    请求体:
    {
        "scenario_description": "下个月做母婴大促...",
        "graph_id": "cb_xxx",        // 可选
        "category": "promotion"      // 可选
    }

    返回:
    {
        "variable_defs": [{key, label, type, min, max, step, default, unit, description}]
    }
    """
    data = request.get_json() or {}
    scenario_description = data.get("scenario_description", "")
    if not scenario_description:
        return jsonify({"success": False, "error": "缺少 scenario_description"}), 400

    try:
        from ...core.nlp.llm import LLMClient
        llm = LLMClient()

        # 获取图谱上下文
        graph_context = ""
        graph_id = data.get("graph_id", "")
        if graph_id:
            try:
                from ...core.graph.context import GraphContext
                gc = GraphContext.from_default_provider()
                ctx = gc.extract_context(graph_id, scenario_description)
                graph_context = ctx.get("context_text", "")
            except Exception:
                pass

        # 如果没有指定图谱，尝试自动找
        if not graph_context:
            try:
                from ...core.graph.context import GraphContext
                gc = GraphContext.from_default_provider()
                auto_gid = gc.find_relevant_graph(scenario_description)
                if auto_gid:
                    ctx = gc.extract_context(auto_gid, scenario_description)
                    graph_context = ctx.get("context_text", "")
            except Exception:
                pass

        graph_section = ""
        if graph_context:
            graph_section = f"""
## 业务知识图谱（从中提取关键业务变量）
{graph_context}
"""

        prompt = f"""根据以下业务场景描述和知识图谱，生成 What-if 仿真变量定义。

## 场景描述
{scenario_description}
{graph_section}
## 要求
生成 4-8 个 What-if 变量，这些变量应该是用户在仿真中可以调节的关键参数。
变量应来自图谱中的实体属性或场景描述中提到的可控因素。

返回 JSON 列表：
[
  {{
    "key": "变量唯一标识（英文下划线命名）",
    "label": "变量中文名称",
    "type": "slider",
    "min": 最小值(数字),
    "max": 最大值(数字),
    "step": 步长(数字),
    "default": 默认值(数字),
    "unit": "单位（如 %、元、天、个）",
    "description": "一句话说明此变量的业务含义"
  }},
  ...
]

注意:
1. type 可选 "slider"(数值)、"toggle"(布尔)、"select"(下拉)
2. toggle 类型: {{"key":"x","label":"y","type":"toggle","default":false,"description":"..."}}
3. select 类型: {{"key":"x","label":"y","type":"select","options":["选项1","选项2"],"default":"选项1","description":"..."}}
4. 变量要具体、可操作，不要太抽象
5. 从图谱实体属性中提取量化指标作为变量
"""
        result = llm.generate_json(prompt)
        if not isinstance(result, list):
            return jsonify({"success": False, "error": "变量生成失败"}), 500

        return jsonify({"success": True, "data": {"variable_defs": result}})

    except Exception as e:
        logger.error(f"变量生成失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@runs_bp.route("/chat", methods=["POST"])
def analysis_chat():
    """
    分析 Agent 对话 — 基于预测结果和业务数据回答用户问题。

    请求体:
    {
        "question": "为什么转化率偏低？",
        "forecast": {...},         // 当前预测结果
        "scenario_description": "...",
        "variables": {...},
        "business_summary": "...",
        "history": [{"role": "user"|"assistant", "content": "..."}]
    }
    """
    data = request.get_json() or {}
    question = data.get("question", "").strip()
    if not question:
        return jsonify({"success": False, "error": "请输入问题"}), 400

    try:
        from ...core.nlp.llm import LLMClient
        llm = LLMClient()

        # 构建上下文
        forecast = data.get("forecast", {})
        context_parts = []
        if data.get("scenario_description"):
            context_parts.append(f"场景描述：{data['scenario_description']}")
        if data.get("business_summary"):
            context_parts.append(f"业务概况：{data['business_summary']}")
        if data.get("variables"):
            var_str = ", ".join(f"{k}={v}" for k, v in data["variables"].items())
            context_parts.append(f"当前变量设置：{var_str}")

        # 注入图谱上下文
        graph_id = data.get("graph_id", "")
        if graph_id:
            try:
                from ...core.graph.context import GraphContext
                gc = GraphContext.from_default_provider()
                ctx = gc.extract_context(graph_id)
                if ctx.get("context_text"):
                    context_parts.append(f"业务知识图谱：\n{ctx['context_text']}")
            except Exception as e:
                logger.debug(f"对话中图谱上下文加载失败: {e}")

        if forecast:
            if forecast.get("summary"):
                context_parts.append(f"预测摘要：{forecast['summary']}")
            if forecast.get("kpis"):
                kpi_str = ", ".join(
                    f"{k['name']}: {k.get('forecast', '?')} (变化 {k.get('change_pct', '?')}%)"
                    for k in forecast["kpis"]
                )
                context_parts.append(f"KPI 预测：{kpi_str}")
            if forecast.get("insights"):
                context_parts.append(f"洞察：{'；'.join(forecast['insights'][:5])}")
            if forecast.get("risks"):
                context_parts.append(f"风险：{'；'.join(forecast['risks'][:5])}")

        context = "\n".join(context_parts)

        # Agent 角色 (OASIS 模式)
        agent_role = data.get("agent_role", "")
        role_prompts = {
            "consumer": (
                "你扮演一个真实的消费者角色。用第一人称回答，表达个人偏好、"
                "购买动机和顾虑。语气自然、口语化。"
            ),
            "kol": (
                "你扮演一个社交媒体 KOL/网红。用第一人称回答，关注内容传播效果、"
                "粉丝互动和品牌合作价值。语气活泼专业。"
            ),
            "brand": (
                "你扮演品牌方的市场负责人。用第一人称回答，关注 ROI、品牌定位、"
                "渠道策略和竞争格局。语气专业商务。"
            ),
            "competitor": (
                "你扮演竞品分析师。用第三方视角分析竞争态势，评估对手可能的"
                "反应策略和市场影响。语气客观深入。"
            ),
        }

        if agent_role in role_prompts:
            system_prompt = (
                f"你是 Crystal Ball 中的「{agent_role}」角色 Agent。{role_prompts[agent_role]}\n"
                f"基于以下仿真上下文回答问题，保持角色一致性。\n\n"
                f"=== 仿真上下文 ===\n{context}"
            )
        else:
            system_prompt = (
                "你是 Crystal Ball 业务分析助手。基于以下业务仿真上下文，"
                "简洁专业地回答用户的问题。回答要具体、有数据支撑，避免空泛。\n\n"
                f"=== 业务上下文 ===\n{context}"
            )

        # 构建消息列表
        messages = [{"role": "system", "content": system_prompt}]
        for msg in data.get("history", [])[-10:]:  # 保留最近 10 条
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": question})

        reply = llm.chat(messages)
        return jsonify({"success": True, "data": {"reply": reply}})

    except Exception as e:
        logger.error(f"分析对话失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
