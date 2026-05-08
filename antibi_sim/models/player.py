"""
玩家数据模型
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Player:
    """玩家类

    Attributes:
        id: 玩家唯一标识
        name: 玩家名称
        role: 角色类型 (clinical_pharmacist, department_director, infection_control_specialist)
        department: 所属科室
        score: 当前得分
        ddd_used: 已使用DDD累计
        prescription_history: 处方历史记录
    """
    id: str
    name: str
    role: str  # clinical_pharmacist, department_director, infection_control_specialist
    department: str
    score: float = 0.0
    ddd_used: float = 0.0
    prescription_history: list = field(default_factory=list)

    def __post_init__(self):
        valid_roles = ["clinical_pharmacist", "department_director", "infection_control_specialist"]
        if self.role not in valid_roles:
            raise ValueError(f"Invalid role: {self.role}. Must be one of {valid_roles}")

    def add_prescription(self, drug_id: str, department_id: str, ddd: float):
        """记录一次处方"""
        self.prescription_history.append({
            "drug_id": drug_id,
            "department_id": department_id,
            "ddd": ddd
        })
        self.ddd_used += ddd

    def reset(self):
        """重置玩家状态（用于新游戏）"""
        self.score = 0.0
        self.ddd_used = 0.0
        self.prescription_history = []
