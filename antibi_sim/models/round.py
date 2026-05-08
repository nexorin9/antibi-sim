"""
回合数据模型
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class Round:
    """回合类

    Attributes:
        round_number: 回合编号
        events: 本回合发生的事件列表
        resistance_changes: 耐药率变化记录 {department_id: {strain_id: change_rate}}
        player_actions: 玩家操作记录
        event_card: 本回合抽取的事件卡
        outbreak_occurred: 是否发生爆发
        outbreak_department: 爆发科室（如果有）
    """
    round_number: int
    events: List[str] = field(default_factory=list)
    resistance_changes: Dict[str, Dict[str, float]] = field(default_factory=dict)
    player_actions: List[Dict[str, Any]] = field(default_factory=list)
    event_card: Optional[str] = None
    outbreak_occurred: bool = False
    outbreak_department: Optional[str] = None

    def add_player_action(self, player_id: str, action: Dict[str, Any]):
        """记录玩家操作"""
        action_record = {
            "player_id": player_id,
            "action": action
        }
        self.player_actions.append(action_record)

    def add_resistance_change(self, department_id: str, strain_id: str, change: float):
        """记录耐药率变化"""
        if department_id not in self.resistance_changes:
            self.resistance_changes[department_id] = {}
        self.resistance_changes[department_id][strain_id] = change

    def add_event(self, event: str):
        """添加事件描述"""
        self.events.append(event)
