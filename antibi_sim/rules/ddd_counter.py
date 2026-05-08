"""
DDD计数规则：累计DDD/千人，触发警告
"""

from typing import Dict, Optional


class DDDCounter:
    """DDD（限定日剂量）计数器

    跟踪各科室/玩家的DDD使用情况，超阈值时触发警告。
    """

    def __init__(self, threshold_per_thousand: float = 50.0):
        """初始化DDD计数器

        Args:
            threshold_per_thousand: 每千人DDD阈值（默认50）
        """
        self.threshold = threshold_per_thousand
        # 累计DDD：key -> (player_id, department_id, drug_id) -> ddd_used
        self._player_ddd: Dict[str, float] = {}
        self._dept_ddd: Dict[str, float] = {}
        self._drug_ddd: Dict[str, float] = {}

    def add_usage(self, player_id: str, department_id: str, drug_id: str, ddd: float):
        """记录一次用药

        Args:
            player_id: 玩家ID
            department_id: 科室ID
            drug_id: 药品ID
            ddd: 使用DDD值
        """
        key_player = f"{player_id}"
        key_dept = f"{department_id}"
        key_drug = f"{drug_id}"

        self._player_ddd[key_player] = self._player_ddd.get(key_player, 0.0) + ddd
        self._dept_ddd[key_dept] = self._dept_ddd.get(key_dept, 0.0) + ddd
        self._drug_ddd[key_drug] = self._drug_ddd.get(key_drug, 0.0) + ddd

    def get_player_ddd(self, player_id: str) -> float:
        """获取玩家的累计DDD"""
        return self._player_ddd.get(player_id, 0.0)

    def get_department_ddd(self, department_id: str) -> float:
        """获取科室的累计DDD"""
        return self._dept_ddd.get(department_id, 0.0)

    def get_drug_ddd(self, drug_id: str) -> float:
        """获取某药品的累计DDD"""
        return self._drug_ddd.get(drug_id, 0.0)

    def check_threshold(self, player_id: str, department_id: str, patient_count: float = 1000.0) -> tuple[bool, str]:
        """检查是否超阈值

        Args:
            player_id: 玩家ID
            department_id: 科室ID
            patient_count: 患者数量（用于计算DDD/千人）

        Returns:
            (is_over_threshold, warning_message)
        """
        dept_ddd = self.get_department_ddd(department_id)
        ddd_per_thousand = (dept_ddd / max(patient_count, 1.0)) * 1000.0

        if ddd_per_thousand > self.threshold:
            return True, f"科室 {department_id} DDD/千人({ddd_per_thousand:.1f})超过阈值({self.threshold})"
        return False, ""

    def get_ddd_per_thousand(self, department_id: str, patient_count: float = 1000.0) -> float:
        """计算DDD/千人"""
        dept_ddd = self.get_department_ddd(department_id)
        return (dept_ddd / max(patient_count, 1.0)) * 1000.0

    def get_top_drugs(self, department_id: str, limit: int = 3) -> list[tuple[str, float]]:
        """获取某科室用量最大的药品

        Returns:
            [(drug_id, ddd), ...]
        """
        dept_prefix = f"{department_id}_"
        # 筛选该科室的所有药品
        dept_drugs = []
        for key, ddd in self._drug_ddd.items():
            if key.startswith(dept_prefix):
                drug_id = key[len(dept_prefix):]
                dept_drugs.append((drug_id, ddd))

        dept_drugs.sort(key=lambda x: x[1], reverse=True)
        return dept_drugs[:limit]

    def reset(self):
        """重置所有计数"""
        self._player_ddd.clear()
        self._dept_ddd.clear()
        self._drug_ddd.clear()

    def reset_player(self, player_id: str):
        """重置某玩家的计数"""
        key = f"{player_id}"
        if key in self._player_ddd:
            del self._player_ddd[key]

    def reset_department(self, department_id: str):
        """重置某科室的计数"""
        key = f"{department_id}"
        if key in self._dept_ddd:
            del self._dept_ddd[key]
        # 同时清除该科室各药品的计数
        prefix = f"{department_id}_"
        keys_to_delete = [k for k in self._drug_ddd.keys() if k.startswith(prefix)]
        for k in keys_to_delete:
            del self._drug_ddd[k]