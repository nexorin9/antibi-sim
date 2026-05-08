"""
科室数据模型
"""

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Department:
    """科室类

    Attributes:
        id: 科室唯一标识
        name: 科室名称
        initial_resistance_matrix: 初始耐药率矩阵 {strain_id: initial_rate}
        patient_load: 患者负荷（影响传播速度）
        current_resistance_matrix: 当前耐药率矩阵 {strain_id: current_rate}
        infection_pressure: 感染压力（影响耐药率变化）
        outbreak_occurred: 是否发生爆发事件
        restrictions: 科室用药限制规则
    """
    id: str
    name: str
    initial_resistance_matrix: Dict[str, float] = field(default_factory=dict)
    patient_load: float = 1.0
    current_resistance_matrix: Dict[str, float] = field(default_factory=dict)
    infection_pressure: float = 1.0
    outbreak_occurred: bool = False
    restrictions: Dict[str, list] = field(default_factory=dict)

    def __post_init__(self):
        # 初始化当前耐药率矩阵
        if not self.current_resistance_matrix:
            self.current_resistance_matrix = dict(self.initial_resistance_matrix)

    def update_resistance_rate(self, strain_id: str, new_rate: float):
        """更新某菌株的耐药率"""
        if not 0.0 <= new_rate <= 1.0:
            raise ValueError(f"Resistance rate must be between 0.0 and 1.0, got {new_rate}")
        self.current_resistance_matrix[strain_id] = new_rate

    def get_resistance_rate(self, strain_id: str) -> float:
        """获取某菌株的当前耐药率"""
        return self.current_resistance_matrix.get(strain_id, 0.0)

    def get_average_resistance(self) -> float:
        """获取科室平均耐药率"""
        if not self.current_resistance_matrix:
            return 0.0
        return sum(self.current_resistance_matrix.values()) / len(self.current_resistance_matrix)

    def reset(self):
        """重置为初始耐药率"""
        self.current_resistance_matrix = dict(self.initial_resistance_matrix)
