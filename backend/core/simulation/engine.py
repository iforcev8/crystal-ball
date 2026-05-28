"""
Crystal Ball — 仿真引擎抽象

定义 SimulationEngine 接口。当前只有通用商业引擎。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class RunStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class RunConfig:
    """仿真运行配置"""
    run_id: str = ""
    engine_type: str = "general"
    graph_id: str = ""
    scenario_description: str = ""
    max_rounds: int = 10
    agent_count: int = 50
    time_zone: str = "Asia/Shanghai"
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RunState:
    """仿真运行时状态"""
    run_id: str = ""
    engine_type: str = "general"
    status: RunStatus = RunStatus.CREATED
    current_round: int = 0
    max_rounds: int = 0
    agent_count: int = 0
    error: Optional[str] = None
    result_dir: Optional[str] = None
    # 每轮摘要（通用引擎用）
    round_summaries: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "engine_type": self.engine_type,
            "status": self.status.value,
            "current_round": self.current_round,
            "max_rounds": self.max_rounds,
            "agent_count": self.agent_count,
            "error": self.error,
            "result_dir": self.result_dir,
            "round_summaries": self.round_summaries[-5:],  # 最近 5 轮
        }


class SimulationEngine(ABC):
    """仿真引擎抽象基类"""

    @abstractmethod
    def engine_info(self) -> Dict[str, str]:
        """返回引擎元信息 {type, name, description}"""
        ...

    @abstractmethod
    def create_run(self, config: RunConfig) -> RunState:
        """创建仿真实例"""
        ...

    @abstractmethod
    def start(self, run_id: str) -> None:
        """启动仿真"""
        ...

    @abstractmethod
    def get_status(self, run_id: str) -> RunState:
        """查询状态"""
        ...

    @abstractmethod
    def cancel(self, run_id: str) -> None:
        """取消运行"""
        ...

    @abstractmethod
    def get_results(self, run_id: str) -> Dict[str, Any]:
        """获取结果"""
        ...
