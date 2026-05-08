"""
规则工厂与验证函数
"""

from typing import Optional, TYPE_CHECKING

from .prescriptive_authority import PrescriptiveAuthorityRule
from .ddd_counter import DDDCounter
from .drug_restriction import DrugRestrictionRule

if TYPE_CHECKING:
    from ..models import Player, Drug


# 全局规则实例
_prescriptive_rule = PrescriptiveAuthorityRule()
_ddd_counter = DDDCounter()
_drug_restriction_rule = DrugRestrictionRule()


def rule_factory(drug_name: str) -> Optional[object]:
    """根据药品名称返回对应规则对象

    Args:
        drug_name: 药品名称或ID

    Returns:
        对应规则对象，如果未找到则返回None
    """
    # 目前返回全局规则实例
    # 未来可扩展为每个药品返回特定规则实例
    restricted_drugs = _drug_restriction_rule.get_restricted_drugs()
    if drug_name in restricted_drugs:
        return _drug_restriction_rule
    return None


def validate_action(
    player: "Player",
    drug: "Drug",
    department_id: str,
    patient_count: float = 1000.0
) -> tuple[bool, str]:
    """综合验证玩家处方行为是否合规

    检查维度：
    1. 处方权限（角色是否能开此药）
    2. 科室禁忌（药品是否在该科室禁用）
    3. DDD阈值（是否超过DDD限制）

    Args:
        player: 玩家对象
        drug: 药品对象
        department_id: 科室ID
        patient_count: 患者数量（用于DDD计算）

    Returns:
        (is_valid, error_message)
        is_valid=True 表示合规，False 表示不合规
    """
    # 1. 检查处方权限
    can_prescribe, reason = _prescriptive_rule.can_prescribe(player.role, drug.id)
    if not can_prescribe:
        return False, f"无处方权限: {reason}"

    # 2. 检查科室禁忌
    is_contraindicated, reason = _drug_restriction_rule.check_contraindication(drug.id, department_id)
    if is_contraindicated:
        return False, f"科室禁忌: {reason}"

    # 3. 检查DDD阈值
    is_over_threshold, warning = _ddd_counter.check_threshold(player.id, department_id, patient_count)
    if is_over_threshold:
        return False, f"DDD超限: {warning}"

    return True, ""


def validate_all_actions(
    player: "Player",
    drugs: list["Drug"],
    department_id: str,
    patient_count: float = 1000.0
) -> dict[str, tuple[bool, str]]:
    """批量验证玩家的多个处方行为

    Args:
        player: 玩家对象
        drugs: 药品列表
        department_id: 科室ID
        patient_count: 患者数量

    Returns:
        {drug_id: (is_valid, error_message), ...}
    """
    results = {}
    for drug in drugs:
        is_valid, error_msg = validate_action(player, drug, department_id, patient_count)
        results[drug.id] = (is_valid, error_msg)
    return results


def get_prescriptive_rule() -> PrescriptiveAuthorityRule:
    """获取处方权限规则实例"""
    return _prescriptive_rule


def get_ddd_counter() -> DDDCounter:
    """获取DDD计数器实例"""
    return _ddd_counter


def get_drug_restriction_rule() -> DrugRestrictionRule:
    """获取药品禁限用规则实例"""
    return _drug_restriction_rule