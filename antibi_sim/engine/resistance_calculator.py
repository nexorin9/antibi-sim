"""
耐药率计算引擎

核心业务逻辑：根据玩家用药选择计算耐药率变化
"""

from typing import Dict, List, Tuple, Optional
from ..models.drug import Drug
from ..models.strain import Strain
from ..models.department import Department


class ResistanceCalculator:
    """耐药率计算器

    根据药物使用情况计算菌株耐药率变化，支持交叉耐药检测和多重耐药菌分析。
    """

    # 交叉耐药矩阵：记录已知的交叉耐药关系
    # 格式：(strain_type_a, strain_type_b) -> cross_resistance_factor
    CROSS_RESISTANCE_MATRIX: Dict[Tuple[str, str], float] = {
        ("MRSA", "MRSE"): 0.8,  # 甲氧西林耐药葡萄球菌间交叉耐药
        ("ESBL", "CRE"): 0.3,   # ESBL与CRE有一定交叉耐药
        ("VRE", "CRE"): 0.5,    # 屎肠球菌与CRE交叉耐药
        ("MRSA", "VRE"): 0.4,   # MRSA与VRE交叉耐药
    }

    # 多重耐药阈值
    MRA_THRESHOLD = 3  # 对3类及以上抗菌药耐药视为多重耐药

    # 耐药率变化上下限
    MIN_RESISTANCE_CHANGE = -0.1  # 敏感化最大幅度
    MAX_RESISTANCE_CHANGE = 0.15  # 耐药化最大幅度

    def __init__(self):
        """初始化计算器"""
        self._pressure_cache: Dict[str, float] = {}

    def calculate_pressure(self, drug: Drug, strain: Strain) -> float:
        """根据药物对菌株的压力计算耐药增量

        Args:
            drug: 药物对象
            strain: 菌株对象

        Returns:
            耐药压力值 (正值表示增加耐药风险，负值表示降低)
        """
        # 获取菌株对该药物的敏感度
        sensitivity = strain.get_sensitivity(drug.id)

        # 基础压力 = 药物的耐药压力系数 * (1 - 敏感度)
        # 敏感度越高，药物效果越好，耐药压力越小
        base_pressure = drug.resistance_pressure * (1.0 - sensitivity)

        # 考虑药物疗效：疗效越高，如果敏感则降低耐药压力
        efficacy_factor = drug.efficacy * sensitivity

        # 最终压力值
        pressure = base_pressure - (efficacy_factor * 0.5)

        # 限制在合理范围内
        return max(self.MIN_RESISTANCE_CHANGE,
                   min(self.MAX_RESISTANCE_CHANGE, pressure))

    def calculate_resistance_change(
        self,
        department: Department,
        drug_usage: List[Tuple[Drug, float]],
        strain_sensitivity_map: Optional[Dict[str, Dict[str, float]]] = None
    ) -> Dict[str, float]:
        """汇总科室用药更新耐药率

        Args:
            department: 科室对象
            drug_usage: 药物使用列表，每项为 (药物对象, 使用量/剂量)
            strain_sensitivity_map: 菌株敏感度映射 {strain_id: {drug_id: sensitivity}}

        Returns:
            各菌株的耐药率变化字典 {strain_id: change_rate}
        """
        changes: Dict[str, float] = {}
        sensitivity_map = strain_sensitivity_map or {}

        # 获取科室所有菌株
        for strain_id in department.current_resistance_matrix.keys():
            total_pressure = 0.0

            for drug, usage in drug_usage:
                # 获取该菌株对该药物的敏感度
                sensitivity = sensitivity_map.get(strain_id, {}).get(drug.id, 0.5)
                # 压力累加（考虑使用量）
                pressure = self.calculate_pressure_from_sensitivity(drug, sensitivity)
                total_pressure += pressure * usage

            # 应用科室感染压力系数
            adjusted_change = total_pressure * department.infection_pressure

            # 当前耐药率越低，变化幅度相对越小（地板效应）
            current_rate = department.get_resistance_rate(strain_id)
            if current_rate < 0.1:
                adjusted_change *= 0.5  # 低耐药时变化减半
            elif current_rate > 0.8:
                adjusted_change *= 0.7  # 高耐药时变化减缓

            changes[strain_id] = adjusted_change

        return changes

    def calculate_pressure_from_sensitivity(self, drug: Drug, sensitivity: float) -> float:
        """根据敏感度计算耐药压力

        Args:
            drug: 药物对象
            sensitivity: 敏感度 (0.0 - 1.0)

        Returns:
            耐药压力值
        """
        # 基础压力 = 药物的耐药压力系数 * (1 - 敏感度)
        base_pressure = drug.resistance_pressure * (1.0 - sensitivity)

        # 考虑药物疗效：疗效越高，如果敏感则降低耐药压力
        efficacy_factor = drug.efficacy * sensitivity

        # 最终压力值
        pressure = base_pressure - (efficacy_factor * 0.5)

        # 限制在合理范围内
        return max(self.MIN_RESISTANCE_CHANGE,
                   min(self.MAX_RESISTANCE_CHANGE, pressure))

    def apply_resistance_change(
        self,
        department: Department,
        changes: Dict[str, float]
    ) -> None:
        """将耐药率变化应用到科室

        Args:
            department: 科室对象
            changes: 各菌株的耐药率变化字典
        """
        for strain_id, change in changes.items():
            current_rate = department.get_resistance_rate(strain_id)
            new_rate = current_rate + change
            # 限制在 [0.0, 1.0] 范围内
            new_rate = max(0.0, min(1.0, new_rate))
            department.update_resistance_rate(strain_id, new_rate)

    def cross_resistance_check(
        self,
        strain_a: Strain,
        strain_b: Strain
    ) -> float:
        """交叉耐药检测

        检测两种菌株之间是否存在交叉耐药关系及其强度。

        Args:
            strain_a: 菌株A
            strain_b: 菌株B

        Returns:
            交叉耐药系数 (0.0 - 1.0)，0表示无交叉耐药
        """
        # 按字母序查找矩阵
        key = tuple(sorted([strain_a.strain_type, strain_b.strain_type]))
        return self.CROSS_RESISTANCE_MATRIX.get(key, 0.0)

    def calculate_cross_resistance_impact(
        self,
        strain_a: Strain,
        strain_b: Strain,
        change_rate: float
    ) -> float:
        """计算交叉耐药对另一菌株的影响

        Args:
            strain_a: 发生耐药率变化的菌株
            strain_b: 受影响的菌株
            change_rate: strain_a的耐药率变化值

        Returns:
            对strain_b的耐药率影响值
        """
        cross_factor = self.cross_resistance_check(strain_a, strain_b)
        # 交叉耐药影响 = 变化值 * 交叉系数 * 0.5（减弱系数）
        return change_rate * cross_factor * 0.5

    def MRA_analysis(self, department: Department) -> Dict[str, any]:
        """多重耐药菌(MRA)分析

        分析科室是否为多重耐药菌高风险区域。

        Args:
            department: 科室对象

        Returns:
            分析结果字典，包含:
            - is_high_risk: 是否为高风险科室
            - mra_strains: 多重耐药菌株列表
            - resistant_drug_classes: 耐药药物类别数
            - overall_resistance_level: 总体耐药水平 (0.0-1.0)
            - recommendations: 防控建议
        """
        results = {
            "is_high_risk": False,
            "mra_strains": [],
            "resistant_drug_classes": 0,
            "overall_resistance_level": department.get_average_resistance(),
            "recommendations": []
        }

        # 分析每个菌株的耐药模式
        resistant_classes_per_strain: Dict[str, set] = {}

        for strain_id, rate in department.current_resistance_matrix.items():
            if rate >= 0.5:  # 耐药率超过50%视为对该药耐药
                # 这里简化处理，实际应关联药物类别信息
                if strain_id not in resistant_classes_per_strain:
                    resistant_classes_per_strain[strain_id] = set()
                # 假设每10%耐药率代表1类药物耐药（简化模型）
                resistant_classes_per_strain[strain_id].add(int(rate * 10))

        # 识别多重耐药菌株（对3类及以上药物耐药）
        for strain_id, resistant_classes in resistant_classes_per_strain.items():
            if len(resistant_classes) >= self.MRA_THRESHOLD:
                results["mra_strains"].append(strain_id)

        # 计算耐药药物类别数
        all_resistant_classes = set()
        for classes in resistant_classes_per_strain.values():
            all_resistant_classes.update(classes)
        results["resistant_drug_classes"] = len(all_resistant_classes)

        # 高风险判定
        avg_resistance = results["overall_resistance_level"]
        if avg_resistance >= 0.5 or len(results["mra_strains"]) >= 2:
            results["is_high_risk"] = True

        # 生成建议
        if results["is_high_risk"]:
            results["recommendations"].append("加强接触隔离措施")
            results["recommendations"].append("增加环境消毒频次")
            results["recommendations"].append("限制高耐药科室患者转入")

        if avg_resistance > 0.3:
            results["recommendations"].append("审慎使用广谱抗菌药")

        return results

    def calculate_outbreak_risk(self, department: Department) -> float:
        """计算机科爆发风险

        基于当前耐药率和患者负荷计算机科耐药菌爆发风险。

        Args:
            department: 科室对象

        Returns:
            爆发风险值 (0.0 - 1.0)
        """
        avg_resistance = department.get_average_resistance()
        patient_load = department.patient_load
        infection_pressure = department.infection_pressure

        # 风险 = 平均耐药率 * 患者负荷系数 * 感染压力系数
        risk = avg_resistance * (patient_load / 1.0) * (infection_pressure / 1.0)

        return min(1.0, risk)

    def reset(self):
        """重置计算器状态（清空缓存）"""
        self._pressure_cache.clear()
