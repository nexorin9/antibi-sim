"""
菌株数据模型
"""

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Strain:
    """菌株类

    Attributes:
        id: 菌株唯一标识
        name: 菌株名称 (如 MRSA, ESBL, CRE)
        full_name: 菌株全称
        strain_type: 菌株类型
        resistance_rate: 当前耐药率 (0.0 - 1.0)
        sensitivity: 对各药物的敏感度字典 {drug_id: sensitivity_score}
        initial_resistance_rate: 初始耐药率
    """
    id: str
    name: str
    full_name: str
    strain_type: str  # MRSA, ESBL, CRE, etc.
    resistance_rate: float = 0.0
    sensitivity: Dict[str, float] = field(default_factory=dict)
    initial_resistance_rate: float = 0.0

    def __post_init__(self):
        if not 0.0 <= self.resistance_rate <= 1.0:
            raise ValueError(f"Resistance rate must be between 0.0 and 1.0, got {self.resistance_rate}")

    def update_resistance(self, new_rate: float):
        """更新耐药率"""
        if not 0.0 <= new_rate <= 1.0:
            raise ValueError(f"Resistance rate must be between 0.0 and 1.0, got {new_rate}")
        self.resistance_rate = new_rate

    def get_sensitivity(self, drug_id: str) -> float:
        """获取某种药物对本菌株的敏感度"""
        return self.sensitivity.get(drug_id, 0.5)  # 默认0.5

    def reset(self):
        """重置为初始耐药率"""
        self.resistance_rate = self.initial_resistance_rate
