"""
Crystal Ball — 通用商业模拟引擎

混合架构: LLM 决策 + 事件驱动时间推进
  - WorldState: 从知识图谱初始化的世界状态
  - EventQueue: 优先级队列驱动时间推进
  - AgentBrain: LLM 为每个 Agent 做决策

适用场景: 供应链、市场营销、组织管理、竞争博弈 —— 任何可以
用"实体 + 关系 + 事件"描述的商业场景。
"""

from __future__ import annotations

import heapq
import json
import os
import threading
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from .engine import RunConfig, RunState, RunStatus, SimulationEngine
from ...core.nlp.llm import LLMClient
from ...settings import settings
from ...utils.logger import get_logger

logger = get_logger("crystal_ball.simulation.general")


# ═══════════════════════════════════════════
#  数据结构
# ═══════════════════════════════════════════

@dataclass
class Agent:
    """世界中的一个参与实体"""
    agent_id: str
    name: str
    role: str                              # 角色描述 (来自图谱 label)
    properties: Dict[str, Any] = field(default_factory=dict)
    state: Dict[str, Any] = field(default_factory=dict)     # 可变状态
    relations: List[Dict[str, str]] = field(default_factory=list)  # [{target, type}]

    def summary(self) -> str:
        lines = [f"[{self.role}] {self.name}"]
        if self.state:
            lines.append(f"  状态: {json.dumps(self.state, ensure_ascii=False)}")
        if self.relations:
            rels = ", ".join(f"{r['type']}→{r['target']}" for r in self.relations[:5])
            lines.append(f"  关系: {rels}")
        return "\n".join(lines)


@dataclass
class Event:
    """一个离散事件"""
    time: int                  # 发生时间（轮次）
    event_id: str = ""
    event_type: str = ""       # 如 "order_placed", "stock_out", "price_change"
    description: str = ""      # 自然语言描述
    source_agent: str = ""     # 触发者
    target_agents: List[str] = field(default_factory=list)  # 受影响者
    payload: Dict[str, Any] = field(default_factory=dict)

    def __lt__(self, other):
        return self.time < other.time

    def to_dict(self) -> Dict[str, Any]:
        return {
            "time": self.time,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "description": self.description,
            "source_agent": self.source_agent,
            "target_agents": self.target_agents,
            "payload": self.payload,
        }


class WorldState:
    """世界状态 —— 所有 Agent 和全局变量的容器"""

    def __init__(self):
        self.agents: Dict[str, Agent] = {}
        self.globals: Dict[str, Any] = {}    # 全局变量 (市场规模、季节、天气...)
        self.event_log: List[Dict[str, Any]] = []

    def add_agent(self, agent: Agent):
        self.agents[agent.agent_id] = agent

    def get_agent(self, agent_id: str) -> Optional[Agent]:
        return self.agents.get(agent_id)

    def snapshot(self) -> Dict[str, Any]:
        """当前世界快照"""
        return {
            "agent_count": len(self.agents),
            "agents": {
                aid: {
                    "name": a.name,
                    "role": a.role,
                    "state": a.state,
                }
                for aid, a in self.agents.items()
            },
            "globals": self.globals,
        }


class EventQueue:
    """最小堆优先级队列"""

    def __init__(self):
        self._heap: List[Event] = []

    def push(self, event: Event):
        if not event.event_id:
            event.event_id = f"evt_{uuid.uuid4().hex[:8]}"
        heapq.heappush(self._heap, event)

    def pop(self) -> Optional[Event]:
        return heapq.heappop(self._heap) if self._heap else None

    def peek_time(self) -> Optional[int]:
        return self._heap[0].time if self._heap else None

    def pop_round(self, round_num: int) -> List[Event]:
        """弹出指定轮次的所有事件"""
        events = []
        while self._heap and self._heap[0].time <= round_num:
            events.append(heapq.heappop(self._heap))
        return events

    def __len__(self):
        return len(self._heap)


# ═══════════════════════════════════════════
#  Agent 大脑 (LLM 决策器)
# ═══════════════════════════════════════════

class AgentBrain:
    """使用 LLM 为 Agent 做决策"""

    def __init__(self, llm: LLMClient):
        self._llm = llm

    def decide(
        self,
        agent: Agent,
        events: List[Event],
        world_snapshot: Dict[str, Any],
        scenario: str,
        round_num: int,
        graph_context: str = "",
    ) -> Dict[str, Any]:
        """
        Agent 收到事件后做出决策。

        返回:
        {
            "reasoning": "思考过程",
            "actions": [
                {"type": "update_state", "key": "inventory", "value": 80},
                {"type": "emit_event", "event_type": "ship_order", "target": "agent_xxx", "description": "..."},
                {"type": "message", "content": "对外发布的消息"}
            ]
        }
        """
        events_text = "\n".join(
            f"  - [{e.event_type}] {e.description} (来自: {e.source_agent})"
            for e in events
        ) or "  (无新事件)"

        # 相关 agent 信息
        related = []
        for rel in agent.relations[:8]:
            target = world_snapshot.get("agents", {}).get(rel["target"])
            if target:
                related.append(f"  - {rel['type']} → {target['name']} ({target['role']})")

        # 图谱知识部分
        graph_section = ""
        if graph_context:
            graph_section = f"""
## 业务知识图谱（你的决策必须参考这些结构化知识）
{graph_context}
"""

        prompt = f"""你是一个商业模拟中的参与者。

## 你的身份
- 名称: {agent.name}
- 角色: {agent.role}
- 当前状态: {json.dumps(agent.state, ensure_ascii=False)}

## 模拟场景
{scenario}
{graph_section}
## 当前轮次: 第 {round_num} 轮

## 你收到的事件
{events_text}

## 你的关系网络
{chr(10).join(related) if related else "  (无)"}

## 全局信息
{json.dumps(world_snapshot.get('globals', {}), ensure_ascii=False)}

请根据以上信息做出决策。返回 JSON 格式：
{{
  "reasoning": "你的思考过程（1-2句话，需引用图谱中的实体/关系作为依据）",
  "actions": [
    {{"type": "update_state", "key": "状态键", "value": "新值"}},
    {{"type": "emit_event", "event_type": "事件类型", "target": "目标agent_id", "description": "事件描述"}},
    {{"type": "message", "content": "对外发布的消息/决定"}}
  ]
}}

要求:
1. actions 可以有 0-3 个，不要过度反应
2. update_state 修改你自己的状态（如库存、资金、满意度）
3. emit_event 产生连锁事件影响其他参与者
4. message 记录你的关键决定
5. 保持角色一致性，行为要合理
6. 你的推理必须引用图谱中的实体和关系，确保决策有知识支撑
"""
        try:
            result = self._llm.generate_json(prompt)
            if not isinstance(result, dict):
                result = {"reasoning": "无法解析决策", "actions": []}
            return result
        except Exception as e:
            logger.warning(f"Agent {agent.name} 决策失败: {e}")
            return {"reasoning": f"决策出错: {e}", "actions": []}


# ═══════════════════════════════════════════
#  通用商业引擎
# ═══════════════════════════════════════════

class GeneralBusinessEngine(SimulationEngine):
    """
    通用商业模拟引擎

    工作流程:
    1. create_run: 从图谱加载 Agent，LLM 生成初始事件
    2. start: 启动模拟循环
    3. 每轮:
       a. 从 EventQueue 弹出本轮事件
       b. 受影响的 Agent 通过 LLM 做决策
       c. 决策产生状态更新和新事件
       d. 记录本轮摘要
    4. 完成后汇总结果
    """

    def __init__(self, llm: Optional[LLMClient] = None):
        self._llm = llm or LLMClient()
        self._brain = AgentBrain(self._llm)
        self._runs: Dict[str, RunState] = {}
        self._worlds: Dict[str, WorldState] = {}
        self._queues: Dict[str, EventQueue] = {}
        self._configs: Dict[str, RunConfig] = {}
        self._threads: Dict[str, threading.Thread] = {}
        self._cancel_flags: Dict[str, bool] = {}
        self._graph_contexts: Dict[str, str] = {}  # run_id → graph context text

    def engine_info(self) -> Dict[str, str]:
        return {
            "type": "general",
            "name": "General Business Simulation",
            "description": "通用商业模拟引擎，基于 LLM 决策 + 事件驱动。"
                           "适用于供应链、市场营销、组织管理、竞争博弈等任意商业场景。",
        }

    # ── 生命周期 ──────────────────────────

    def create_run(self, config: RunConfig) -> RunState:
        run_id = config.run_id or f"run_{uuid.uuid4().hex[:12]}"
        result_dir = os.path.join(settings.upload_dir, "runs", run_id)
        os.makedirs(result_dir, exist_ok=True)

        # 初始化世界
        world = WorldState()
        queue = EventQueue()

        # 从图谱加载 Agent
        if config.graph_id:
            self._load_agents_from_graph(config.graph_id, world)
            # 提取图谱上下文用于注入 Agent 决策
            try:
                from ..graph.context import GraphContext
                gc = GraphContext.from_default_provider()
                ctx = gc.extract_context(config.graph_id, config.scenario_description)
                self._graph_contexts[run_id] = ctx.get("context_text", "")
            except Exception as e:
                logger.warning(f"图谱上下文提取失败: {e}")
                self._graph_contexts[run_id] = ""
        else:
            logger.warning(f"未提供 graph_id，将使用场景描述生成 Agent")
            self._generate_agents_from_description(config, world)
            # 尝试自动找到图谱
            try:
                from ..graph.context import GraphContext
                gc = GraphContext.from_default_provider()
                auto_gid = gc.find_relevant_graph(config.scenario_description)
                if auto_gid:
                    ctx = gc.extract_context(auto_gid, config.scenario_description)
                    self._graph_contexts[run_id] = ctx.get("context_text", "")
                    logger.info(f"自动关联图谱: {auto_gid}")
                else:
                    self._graph_contexts[run_id] = ""
            except Exception:
                self._graph_contexts[run_id] = ""

        # 如果有场景描述，让 LLM 生成初始事件
        if config.scenario_description:
            self._generate_initial_events(config, world, queue)

        # 保存配置
        config.run_id = run_id
        config_path = os.path.join(result_dir, "config.json")
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump({
                "run_id": run_id,
                "engine_type": "general",
                "graph_id": config.graph_id,
                "scenario_description": config.scenario_description,
                "max_rounds": config.max_rounds,
                "agent_count": len(world.agents),
                **config.extra,
            }, f, ensure_ascii=False, indent=2)

        state = RunState(
            run_id=run_id,
            engine_type="general",
            status=RunStatus.CREATED,
            max_rounds=config.max_rounds,
            agent_count=len(world.agents),
            result_dir=result_dir,
        )

        self._runs[run_id] = state
        self._worlds[run_id] = world
        self._queues[run_id] = queue
        self._configs[run_id] = config
        self._cancel_flags[run_id] = False

        logger.info(f"通用商业模拟已创建: {run_id} ({len(world.agents)} agents, "
                     f"{len(queue)} 初始事件)")
        return state

    def start(self, run_id: str) -> None:
        state = self._runs.get(run_id)
        if not state:
            raise ValueError(f"未找到仿真实例: {run_id}")

        state.status = RunStatus.RUNNING
        thread = threading.Thread(
            target=self._simulation_loop,
            args=(run_id,),
            daemon=True,
        )
        self._threads[run_id] = thread
        thread.start()
        logger.info(f"通用商业模拟已启动: {run_id}")

    def get_status(self, run_id: str) -> RunState:
        state = self._runs.get(run_id)
        if not state:
            raise ValueError(f"未找到仿真实例: {run_id}")
        return state

    def cancel(self, run_id: str) -> None:
        self._cancel_flags[run_id] = True
        state = self._runs.get(run_id)
        if state:
            state.status = RunStatus.CANCELLED
        logger.info(f"通用商业模拟已取消: {run_id}")

    def get_results(self, run_id: str) -> Dict[str, Any]:
        state = self._runs.get(run_id)
        if not state or not state.result_dir:
            return {"error": "未找到仿真实例"}

        result_file = os.path.join(state.result_dir, "result.json")
        if os.path.exists(result_file):
            with open(result_file, "r", encoding="utf-8") as f:
                return json.load(f)

        # 实时返回当前状态
        world = self._worlds.get(run_id)
        return {
            "run_id": run_id,
            "engine_type": "general",
            "status": state.status.value,
            "current_round": state.current_round,
            "world_snapshot": world.snapshot() if world else {},
            "round_summaries": state.round_summaries,
        }

    # ── 模拟主循环 ──────────────────────────

    def _simulation_loop(self, run_id: str):
        state = self._runs[run_id]
        world = self._worlds[run_id]
        queue = self._queues[run_id]
        config = self._configs[run_id]
        scenario = config.scenario_description

        try:
            for round_num in range(1, config.max_rounds + 1):
                if self._cancel_flags.get(run_id):
                    break

                state.current_round = round_num
                graph_context = self._graph_contexts.get(run_id, "")
                round_summary = self._run_round(
                    run_id, round_num, world, queue, scenario, graph_context
                )
                state.round_summaries.append(round_summary)

                # 保存进度
                self._save_progress(state, world)

                # 如果没有更多事件且没有 agent 行动，可以提前结束
                if (len(queue) == 0
                        and round_summary.get("total_actions", 0) == 0
                        and round_num > 2):
                    logger.info(f"轮次 {round_num}: 无更多事件，提前结束")
                    break

            state.status = RunStatus.COMPLETED
            self._save_final_result(run_id, state, world)
            logger.info(f"通用商业模拟完成: {run_id}")

        except Exception as e:
            state.status = RunStatus.FAILED
            state.error = str(e)
            logger.error(f"通用商业模拟失败: {run_id} - {e}")

    def _run_round(
        self,
        run_id: str,
        round_num: int,
        world: WorldState,
        queue: EventQueue,
        scenario: str,
        graph_context: str = "",
    ) -> Dict[str, Any]:
        """执行一轮模拟"""
        # 1. 弹出本轮事件
        events = queue.pop_round(round_num)

        # 如果没有事件，让 LLM 生成推进事件
        if not events and round_num > 1:
            events = self._generate_progression_events(round_num, world, scenario)
            for e in events:
                world.event_log.append(e.to_dict())

        # 2. 按目标 Agent 分组
        agent_events: Dict[str, List[Event]] = {}
        for event in events:
            if event.target_agents:
                for target in event.target_agents:
                    agent_events.setdefault(target, []).append(event)
            else:
                # 广播事件：发给所有 Agent
                for aid in world.agents:
                    agent_events.setdefault(aid, []).append(event)

        # 3. 每个受影响的 Agent 做决策
        snapshot = world.snapshot()
        all_actions = []
        new_events = []

        for agent_id, agent_evts in agent_events.items():
            agent = world.get_agent(agent_id)
            if not agent:
                continue

            decision = self._brain.decide(
                agent=agent,
                events=agent_evts,
                world_snapshot=snapshot,
                scenario=scenario,
                round_num=round_num,
                graph_context=graph_context,
            )

            # 4. 执行决策
            for action in decision.get("actions", []):
                action["agent_id"] = agent_id
                action["agent_name"] = agent.name
                action["round"] = round_num
                all_actions.append(action)

                if action["type"] == "update_state":
                    agent.state[action["key"]] = action["value"]

                elif action["type"] == "emit_event":
                    new_event = Event(
                        time=round_num + 1,  # 下一轮触发
                        event_type=action.get("event_type", "chain_event"),
                        description=action.get("description", ""),
                        source_agent=agent_id,
                        target_agents=[action["target"]] if action.get("target") else [],
                    )
                    queue.push(new_event)
                    new_events.append(new_event.to_dict())

        # 5. 记录事件日志
        for event in events:
            world.event_log.append(event.to_dict())

        summary = {
            "round": round_num,
            "events_processed": len(events),
            "agents_acted": len(agent_events),
            "total_actions": len(all_actions),
            "new_events_generated": len(new_events),
            "actions": all_actions[:20],  # 截断，避免过长
        }

        logger.info(
            f"轮次 {round_num}: {len(events)} 事件, "
            f"{len(agent_events)} agent 行动, "
            f"{len(new_events)} 新事件"
        )
        return summary

    # ── 从图谱加载 Agent ──────────────────

    def _load_agents_from_graph(self, graph_id: str, world: WorldState):
        """从 LadybugDB 图谱加载节点为 Agent"""
        try:
            from ...api.v1.datasources import _get_graph_provider
            provider = _get_graph_provider()

            # 查询所有实体节点
            nodes = provider.query_cypher(
                graph_id,
                "MATCH (n:Entity) RETURN n.uuid, n.name, n.label, n.properties"
            )
            for row in nodes:
                uid, name, label, props_str = row
                props = json.loads(props_str) if props_str else {}
                agent = Agent(
                    agent_id=uid,
                    name=name or uid,
                    role=label or "participant",
                    properties=props,
                    state=dict(props),  # 初始状态 = 属性副本
                )
                world.add_agent(agent)

            # 查询关系
            rels = provider.query_cypher(
                graph_id,
                "MATCH (a:Entity)-[r:Relation]->(b:Entity) "
                "RETURN a.uuid, r.relation_type, b.uuid"
            )
            for src, rel_type, tgt in rels:
                agent = world.get_agent(src)
                if agent:
                    agent.relations.append({"target": tgt, "type": rel_type})

            logger.info(f"从图谱加载 {len(world.agents)} 个 Agent")

        except Exception as e:
            logger.warning(f"从图谱加载失败: {e}，将使用场景描述生成")

    def _generate_agents_from_description(self, config: RunConfig, world: WorldState):
        """如果没有图谱，让 LLM 根据场景描述生成 Agent"""
        prompt = f"""根据以下商业场景描述，生成参与模拟的角色列表。

场景描述: {config.scenario_description}
要求的角色数量: 大约 {config.agent_count} 个

返回 JSON 列表：
[
  {{
    "name": "角色名称",
    "role": "角色类型（如: 工厂, 分销商, 零售商, 消费者, KOL）",
    "properties": {{"关键属性": "值"}}
  }},
  ...
]

要求:
1. 角色要覆盖场景中的各个环节
2. 每种角色可以有多个实例
3. properties 包含该角色的初始属性（如库存、资金、偏好等）
"""
        try:
            agents_data = self._llm.generate_json(prompt)
            if isinstance(agents_data, list):
                for i, a in enumerate(agents_data):
                    agent = Agent(
                        agent_id=f"agent_{i:04d}",
                        name=a.get("name", f"Agent_{i}"),
                        role=a.get("role", "participant"),
                        properties=a.get("properties", {}),
                        state=dict(a.get("properties", {})),
                    )
                    world.add_agent(agent)
            logger.info(f"LLM 生成 {len(world.agents)} 个 Agent")
        except Exception as e:
            logger.error(f"Agent 生成失败: {e}")

    # ── 事件生成 ──────────────────────────

    def _generate_initial_events(
        self, config: RunConfig, world: WorldState, queue: EventQueue
    ):
        """LLM 根据场景生成初始事件序列"""
        agent_list = "\n".join(
            f"  - {a.name} ({a.role})" for a in list(world.agents.values())[:20]
        )
        prompt = f"""根据以下商业模拟场景，生成初始事件序列。

场景: {config.scenario_description}
模拟轮次: {config.max_rounds} 轮
参与者:
{agent_list}

返回 JSON 列表，每个事件:
[
  {{
    "time": 1,
    "event_type": "事件类型标签",
    "description": "事件的自然语言描述",
    "target_agents": ["受影响的角色名称"],
    "payload": {{}}
  }},
  ...
]

要求:
1. 事件的 time 分布在 1 到 {config.max_rounds} 之间
2. 事件要合理推进场景发展
3. 包含 3-8 个关键事件作为驱动力
4. target_agents 使用角色名称
"""
        try:
            events_data = self._llm.generate_json(prompt)
            if isinstance(events_data, list):
                # 建立 name → id 映射
                name_to_id = {a.name: aid for aid, a in world.agents.items()}

                for e in events_data:
                    targets = []
                    for tname in e.get("target_agents", []):
                        if tname in name_to_id:
                            targets.append(name_to_id[tname])

                    event = Event(
                        time=int(e.get("time", 1)),
                        event_type=e.get("event_type", "scenario_event"),
                        description=e.get("description", ""),
                        target_agents=targets if targets else list(world.agents.keys()),
                        payload=e.get("payload", {}),
                    )
                    queue.push(event)

            logger.info(f"LLM 生成 {len(queue)} 个初始事件")
        except Exception as e:
            logger.error(f"初始事件生成失败: {e}")

    def _generate_progression_events(
        self, round_num: int, world: WorldState, scenario: str
    ) -> List[Event]:
        """当没有排队事件时，LLM 推进故事"""
        recent_log = world.event_log[-5:] if world.event_log else []
        prompt = f"""商业模拟已进行到第 {round_num} 轮，当前没有待处理事件。

场景: {scenario}
最近事件:
{json.dumps(recent_log, ensure_ascii=False, indent=2) if recent_log else '(无)'}

当前世界状态（部分）:
{json.dumps(
    {a.name: a.state for a in list(world.agents.values())[:10]},
    ensure_ascii=False
)}

请生成 1-2 个推进故事发展的新事件，返回 JSON 列表:
[{{"event_type": "...", "description": "...", "target_agents": []}}]
"""
        try:
            events_data = self._llm.generate_json(prompt)
            events = []
            if isinstance(events_data, list):
                for e in events_data:
                    events.append(Event(
                        time=round_num,
                        event_type=e.get("event_type", "progression"),
                        description=e.get("description", ""),
                        target_agents=[],  # 广播
                    ))
            return events
        except Exception:
            return []

    # ── 持久化 ──────────────────────────

    def _save_progress(self, state: RunState, world: WorldState):
        if not state.result_dir:
            return
        progress = {
            "current_round": state.current_round,
            "agent_states": {
                aid: {"name": a.name, "role": a.role, "state": a.state}
                for aid, a in world.agents.items()
            },
        }
        path = os.path.join(state.result_dir, "progress.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(progress, f, ensure_ascii=False, indent=2)

    def _save_final_result(self, run_id: str, state: RunState, world: WorldState):
        if not state.result_dir:
            return
        result = {
            "run_id": run_id,
            "engine_type": "general",
            "status": state.status.value,
            "total_rounds": state.current_round,
            "agent_count": len(world.agents),
            "final_states": {
                aid: {
                    "name": a.name,
                    "role": a.role,
                    "initial_properties": a.properties,
                    "final_state": a.state,
                }
                for aid, a in world.agents.items()
            },
            "event_log": world.event_log,
            "round_summaries": state.round_summaries,
            "globals": world.globals,
        }
        path = os.path.join(state.result_dir, "result.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        logger.info(f"结果已保存: {path}")


# 全局单例
_engine: Optional[GeneralBusinessEngine] = None


def get_general_engine() -> GeneralBusinessEngine:
    global _engine
    if _engine is None:
        _engine = GeneralBusinessEngine()
    return _engine
