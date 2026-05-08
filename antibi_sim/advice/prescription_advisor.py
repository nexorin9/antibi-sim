"""处方建议器：基于历史数据为玩家提供用药建议（非强制辅助功能）"""
from dataclasses import dataclass
from typing import Optional

from ..models import Drug, Strain, Department, GameState


@dataclass
class AdviceResult:
    """建议结果"""
    drug: Drug
    confidence: float  # 0.0-1.0
    reason: str
    alternative_drugs: list[Drug]


class PrescriptionAdvisor:
    """处方建议器（不影响游戏核心流程）"""

    def __init__(self):
        self._history_cache: list[GameState] = []

    def analyze_history(self, game_history: list[GameState]) -> dict:
        """分析历史用药模式"""
        self._history_cache = game_history

        analysis = {
            'total_prescriptions': 0,
            'drug_usage_count': {},
            'department_usage': {},
            'resistance_trends': {},
            'average_ddd_per_round': {},
        }

        for state in game_history:
            for player in state.players:
                for rx in player.prescription_history:
                    analysis['total_prescriptions'] += 1
                    drug_name = rx['drug_name']
                    dept_name = rx['department']

                    analysis['drug_usage_count'][drug_name] = \
                        analysis['drug_usage_count'].get(drug_name, 0) + 1
                    analysis['department_usage'][dept_name] = \
                        analysis['department_usage'].get(dept_name, 0) + 1

        return analysis

    def suggest_drug(
        self,
        patient_profile: dict,
        resistance_matrix: dict[str, float]
    ) -> list[AdviceResult]:
        """返回建议药品列表（按推荐度排序）"""
        suggestions = []
        target_resistance = resistance_matrix

        # 按耐药率升序排序（耐药率低的优先）
        sorted_resistances = sorted(
            target_resistance.items(),
            key=lambda x: x[1]
        )

        # 构建建议
        for strain_name, res_rate in sorted_resistances:
            if res_rate < 0.3:
                confidence = 0.9
                reason = f"耐药率低({res_rate:.1%})"
            elif res_rate < 0.5:
                confidence = 0.6
                reason = f"耐药率中等({res_rate:.1%})"
            elif res_rate < 0.7:
                confidence = 0.3
                reason = f"耐药率较高({res_rate:.1%})，建议联合用药"
            else:
                confidence = 0.1
                reason = f"耐药率高({res_rate:.1%})，建议更换方案"

            suggestions.append(AdviceResult(
                drug=None,
                confidence=confidence,
                reason=reason,
                alternative_drugs=[]
            ))

        return suggestions

    def explain_advice(self, advice: AdviceResult) -> str:
        """生成解释文本（用于UI展示）"""
        if advice.drug is None:
            return advice.reason

        return (
            f"推荐药物：{advice.drug.name}\n"
            f"分类：{advice.drug.category}\n"
            f"置信度：{advice.confidence:.0%}\n"
            f"理由：{advice.reason}\n"
            f"备选：{[d.name for d in advice.alternative_drugs]}"
        )

    def advice_confidence_score(self, suggestion: AdviceResult) -> float:
        """置信度评分"""
        return suggestion.confidence