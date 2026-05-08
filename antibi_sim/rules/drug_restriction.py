"""
药品禁限用规则引擎
"""

from typing import List, Dict, Tuple, Optional


class DrugRestrictionRule:
    """药品禁限用规则引擎

    定义各药品的禁忌科室、特殊检查要求等限制。
    """

    def __init__(self):
        # 药品 -> 禁忌科室列表
        self._contraindications: Dict[str, List[str]] = {
            "vancomycin": ["ICU", "NICU"],  # 特殊级抗菌药，ICU限制使用
            "meropenem": ["ICU"],  # 碳青霉烯类，ICU限制
            "imipenem": ["ICU"],
            "colistin": ["ICU", "NICU", "PICU"],  # 多黏菌素，儿科限制
            "linezolid": ["ICU", "NICU", "PICU"],
            "piperacillin": ["ICU"],  # 哌拉西林，ICU需特殊审批
        }

        # 药品 -> 需要额外检查的项目
        self._required_checks: Dict[str, List[str]] = {
            "vancomycin": ["肾功能检查", "血药浓度监测"],
            "meropenem": ["肾功能检查"],
            "imipenem": ["肾功能检查"],
            "colistin": ["肾功能检查", "血药浓度监测", "神经毒性监测"],
            "linezolid": ["血小板计数", "血红蛋白监测"],
            "piperacillin": ["过敏史确认"],
        }

        # 药品 -> 处方权限要求
        self._authority_requirements: Dict[str, List[str]] = {
            "vancomycin": ["副主任医师及以上"],
            "meropenem": ["副主任医师及以上"],
            "imipenem": ["副主任医师及以上"],
            "colistin": ["主任医师"],
            "linezolid": ["副主任医师及以上"],
            "piperacillin": ["主治医师及以上"],
        }

        # 科室特殊限制（如医保限制）
        self._department_restrictions: Dict[str, List[str]] = {
            "ICU": ["vancomycin", "meropenem", "imipenem", "colistin", "linezolid"],
            "NICU": ["vancomycin", "colistin", "linezolid", "piperacillin"],
            "PICU": ["colistin", "linezolid"],
        }

    def check_contraindication(self, drug_id: str, department_id: str) -> Tuple[bool, str]:
        """检查药品在科室是否禁忌

        Args:
            drug_id: 药品ID
            department_id: 科室ID

        Returns:
            (is_contraindicated, reason)
        """
        contraindicated_depts = self._contraindications.get(drug_id, [])
        if department_id in contraindicated_depts:
            return True, f"药品 {drug_id} 在 {department_id} 禁用（禁忌）"

        # 检查科室特殊限制
        dept_restrictions = self._department_restrictions.get(department_id, [])
        if drug_id in dept_restrictions:
            return True, f"{department_id} 限制使用 {drug_id}"

        return False, ""

    def get_required_checks(self, drug_id: str) -> List[str]:
        """获取某药品需要额外检查的项目"""
        return self._required_checks.get(drug_id, [])

    def get_authority_requirement(self, drug_id: str) -> Optional[str]:
        """获取某药品的处方权限要求"""
        reqs = self._authority_requirements.get(drug_id, [])
        if reqs:
            return "; ".join(reqs)
        return None

    def get_contraindicated_departments(self, drug_id: str) -> List[str]:
        """获取某药品的禁忌科室列表"""
        return self._contraindications.get(drug_id, [])

    def is_restricted_drug(self, drug_id: str) -> bool:
        """判断是否为管制级/特殊级抗菌药"""
        return drug_id in self._authority_requirements

    def get_restricted_drugs(self) -> List[str]:
        """获取所有管制级药品列表"""
        return list(self._authority_requirements.keys())

    def add_contraindication(self, drug_id: str, department_id: str):
        """添加药品禁忌科室"""
        if drug_id not in self._contraindications:
            self._contraindications[drug_id] = []
        if department_id not in self._contraindications[drug_id]:
            self._contraindications[drug_id].append(department_id)

    def add_department_restriction(self, department_id: str, drug_id: str):
        """添加科室药品限制"""
        if department_id not in self._department_restrictions:
            self._department_restrictions[department_id] = []
        if drug_id not in self._department_restrictions[department_id]:
            self._department_restrictions[department_id].append(drug_id)