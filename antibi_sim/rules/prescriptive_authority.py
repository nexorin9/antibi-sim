"""
到处方权限规则：角色 → 可开药品
"""

from typing import List, Dict, Set


class PrescriptiveAuthorityRule:
    """到处方权限规则

    定义各角色可处方哪些药品，以及特殊权限。
    """

    def __init__(self):
        # 角色权限映射：role -> set of drug_ids
        self._authority_map: Dict[str, Set[str]] = {
            "clinical_pharmacist": {
                "penicillin",
                "amoxicillin",
                "cephalexin",
                "ceftriaxone",
                "azithromycin",
                "ciprofloxacin",
            },
            "department_director": {
                "penicillin",
                "amoxicillin",
                "cephalexin",
                "ceftriaxone",
                "azithromycin",
                "ciprofloxacin",
                "vancomycin",
                "meropenem",
                "imipenem",
                "piperacillin",
            },
            "infection_control_specialist": {
                "penicillin",
                "amoxicillin",
                "cephalexin",
                "ceftriaxone",
                "azithromycin",
                "ciprofloxacin",
                "vancomycin",
                "meropenem",
                "imipenem",
                "piperacillin",
                "colistin",
                "linezolid",
            },
        }
        # 可开特殊级抗菌药的额外权限（如需额外认证）
        self._special_permissions: Dict[str, Set[str]] = {
            "clinical_pharmacist": set(),
            "department_director": {"vancomycin", "meropenem", "imipenem"},
            "infection_control_specialist": {
                "vancomycin",
                "meropenem",
                "imipenem",
                "colistin",
                "linezolid",
            },
        }

    def can_prescribe(self, role: str, drug_id: str) -> tuple[bool, str]:
        """检查角色是否可以处方某药品

        Args:
            role: 角色类型
            drug_id: 药品ID

        Returns:
            (can_prescribe, reason)
        """
        if role not in self._authority_map:
            return False, f"未知角色: {role}"

        authority = self._authority_map[role]
        if drug_id in authority:
            return True, ""

        # 检查特殊权限
        special = self._special_permissions.get(role, set())
        if drug_id in special:
            return True, f"需特殊权限（已授权）: {drug_id}"

        return False, f"角色 {role} 无权处方药品 {drug_id}"

    def get_allowed_drugs(self, role: str) -> List[str]:
        """获取某角色可处的全部药品列表"""
        if role not in self._authority_map:
            return []
        authority = self._authority_map[role]
        special = self._special_permissions.get(role, set())
        return list(authority | special)

    def get_restricted_drugs(self, role: str) -> List[str]:
        """获取某角色不可处的药品列表"""
        all_drugs = {"penicillin", "amoxicillin", "cephalexin", "ceftriaxone",
                     "azithromycin", "ciprofloxacin", "vancomycin", "meropenem",
                     "imipenem", "piperacillin", "colistin", "linezolid"}
        allowed = set(self.get_allowed_drugs(role))
        return [d for d in all_drugs if d not in allowed]

    def add_authority(self, role: str, drug_id: str):
        """添加角色权限"""
        if role not in self._authority_map:
            self._authority_map[role] = set()
        self._authority_map[role].add(drug_id)

    def remove_authority(self, role: str, drug_id: str):
        """移除角色权限"""
        if role in self._authority_map:
            self._authority_map[role].discard(drug_id)
        if role in self._special_permissions:
            self._special_permissions[role].discard(drug_id)