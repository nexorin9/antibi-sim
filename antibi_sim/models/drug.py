"""
药物数据模型
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Drug:
    """药物类

    Attributes:
        id: 药物唯一标识
        name: 药物名称
        category: 药物类别 (penicillins, cephalosporins, carbapenems, vancomycin, quinolones, etc.)
        efficacy: 基础疗效 (0.0 - 1.0)
        resistance_pressure: 耐药压力系数 (使用后对耐药率的影响程度)
        cost: 药品成本
        ddd: 限定日剂量
        restricted_roles: 可处方角色列表
        contraindications: 禁忌科室列表
    """
    id: str
    name: str
    category: str
    efficacy: float = 0.8
    resistance_pressure: float = 0.1  # 对耐药率的影响系数
    cost: float = 10.0
    ddd: float = 1.0  # 限定日剂量
    restricted_roles: List[str] = field(default_factory=list)
    contraindications: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not 0.0 <= self.efficacy <= 1.0:
            raise ValueError(f"Efficacy must be between 0.0 and 1.0, got {self.efficacy}")
        if not 0.0 <= self.resistance_pressure <= 1.0:
            raise ValueError(f"Resistance pressure must be between 0.0 and 1.0, got {self.resistance_pressure}")

    def can_prescribe(self, role: str, department: str) -> tuple[bool, str]:
        """检查是否可处方

        Returns:
            (can_prescribe, reason)
        """
        if role not in self.restricted_roles:
            return True, ""
        if department in self.contraindications:
            return False, f"科室 {department} 禁用该药物"
        return True, ""
