"""
规则引擎测试
"""

import pytest
from antibi_sim.rules import (
    PrescriptiveAuthorityRule,
    DDDCounter,
    DrugRestrictionRule,
    rule_factory,
    validate_action,
    validate_all_actions,
)
from antibi_sim.models import Player, Drug


class TestPrescriptiveAuthorityRule:
    """测试处方权限规则"""

    def setup_method(self):
        self.rule = PrescriptiveAuthorityRule()

    def test_clinical_pharmacist_basic_drugs(self):
        """临床药师可开基础药品"""
        assert self.rule.can_prescribe("clinical_pharmacist", "penicillin")[0] is True
        assert self.rule.can_prescribe("clinical_pharmacist", "ceftriaxone")[0] is True
        assert self.rule.can_prescribe("clinical_pharmacist", "azithromycin")[0] is True

    def test_clinical_pharmacist_restricted_drugs(self):
        """临床药师不能开特殊药品"""
        assert self.rule.can_prescribe("clinical_pharmacist", "vancomycin")[0] is False
        assert self.rule.can_prescribe("clinical_pharmacist", "meropenem")[0] is False
        assert self.rule.can_prescribe("clinical_pharmacist", "colistin")[0] is False

    def test_department_director_extended_drugs(self):
        """科室主任可开更多药品"""
        assert self.rule.can_prescribe("department_director", "vancomycin")[0] is True
        assert self.rule.can_prescribe("department_director", "meropenem")[0] is True
        assert self.rule.can_prescribe("department_director", "colistin")[0] is False  # 仍限制

    def test_infection_control_specialist_full_access(self):
        """感控专家可开所有药品"""
        assert self.rule.can_prescribe("infection_control_specialist", "vancomycin")[0] is True
        assert self.rule.can_prescribe("infection_control_specialist", "meropenem")[0] is True
        assert self.rule.can_prescribe("infection_control_specialist", "colistin")[0] is True
        assert self.rule.can_prescribe("infection_control_specialist", "linezolid")[0] is True

    def test_unknown_role(self):
        """未知角色返回False"""
        can, reason = self.rule.can_prescribe("unknown_role", "penicillin")
        assert can is False
        assert "未知角色" in reason

    def test_get_allowed_drugs(self):
        """获取允许药品列表"""
        drugs = self.rule.get_allowed_drugs("clinical_pharmacist")
        assert "penicillin" in drugs
        assert "vancomycin" not in drugs

        drugs = self.rule.get_allowed_drugs("infection_control_specialist")
        assert "vancomycin" in drugs
        assert "colistin" in drugs

    def test_get_restricted_drugs(self):
        """获取限制药品列表"""
        restricted = self.rule.get_restricted_drugs("clinical_pharmacist")
        assert "vancomycin" in restricted
        assert "meropenem" in restricted


class TestDDDCounter:
    """测试DDD计数器"""

    def setup_method(self):
        self.counter = DDDCounter(threshold_per_thousand=50.0)

    def test_add_usage(self):
        """添加用药记录"""
        self.counter.add_usage("player1", "ICU", "penicillin", 1.0)
        assert self.counter.get_player_ddd("player1") == 1.0
        assert self.counter.get_department_ddd("ICU") == 1.0

    def test_multiple_usage(self):
        """多次用药累计"""
        self.counter.add_usage("player1", "ICU", "penicillin", 1.0)
        self.counter.add_usage("player1", "ICU", "ceftriaxone", 2.0)
        assert self.counter.get_player_ddd("player1") == 3.0
        assert self.counter.get_department_ddd("ICU") == 3.0

    def test_check_threshold_under(self):
        """DDD未超阈值"""
        self.counter.add_usage("player1", "ICU", "penicillin", 20.0)
        is_over, msg = self.counter.check_threshold("player1", "ICU", patient_count=1000)
        assert is_over is False

    def test_check_threshold_over(self):
        """DDD超阈值"""
        self.counter.add_usage("player1", "ICU", "penicillin", 60.0)
        is_over, msg = self.counter.check_threshold("player1", "ICU", patient_count=1000)
        assert is_over is True
        assert "超过阈值" in msg

    def test_ddd_per_thousand(self):
        """计算DDD/千人"""
        self.counter.add_usage("player1", "ICU", "penicillin", 30.0)
        rate = self.counter.get_ddd_per_thousand("ICU", patient_count=500)
        assert rate == 60.0  # 30/500*1000 = 60

    def test_reset(self):
        """重置计数器"""
        self.counter.add_usage("player1", "ICU", "penicillin", 10.0)
        self.counter.reset()
        assert self.counter.get_player_ddd("player1") == 0.0
        assert self.counter.get_department_ddd("ICU") == 0.0


class TestDrugRestrictionRule:
    """测试药品禁限用规则"""

    def setup_method(self):
        self.rule = DrugRestrictionRule()

    def test_vancomycin_contraindicated_ic(self):
        """万古霉素在ICU禁忌"""
        is_contra, msg = self.rule.check_contraindication("vancomycin", "ICU")
        assert is_contra is True
        assert "ICU" in msg

    def test_penicillin_no_contraindication(self):
        """青霉素无科室禁忌"""
        is_contra, msg = self.rule.check_contraindication("penicillin", "ICU")
        assert is_contra is False

    def test_get_required_checks(self):
        """获取需要额外检查的项目"""
        checks = self.rule.get_required_checks("vancomycin")
        assert "肾功能检查" in checks
        assert "血药浓度监测" in checks

        checks = self.rule.get_required_checks("penicillin")
        assert len(checks) == 0

    def test_get_authority_requirement(self):
        """获取处方权限要求"""
        req = self.rule.get_authority_requirement("vancomycin")
        assert req is not None
        assert "副主任医师" in req

        req = self.rule.get_authority_requirement("penicillin")
        assert req is None

    def test_is_restricted_drug(self):
        """判断是否为管制级药品"""
        assert self.rule.is_restricted_drug("vancomycin") is True
        assert self.rule.is_restricted_drug("meropenem") is True
        assert self.rule.is_restricted_drug("penicillin") is False


class TestRuleFactory:
    """测试规则工厂"""

    def test_rule_factory_restricted(self):
        """管制药品返回规则对象"""
        rule = rule_factory("vancomycin")
        assert rule is not None

    def test_rule_factory_normal(self):
        """普通药品返回None"""
        rule = rule_factory("penicillin")
        assert rule is None


class TestValidateAction:
    """测试综合验证"""

    def setup_method(self):
        self.player = Player(
            id="player1",
            name="测试药师",
            role="clinical_pharmacist",
            department="ICU"
        )
        self.drug = Drug(
            id="penicillin",
            name="青霉素",
            category="penicillins",
            efficacy=0.8,
            resistance_pressure=0.1,
            cost=10.0,
            ddd=1.0
        )

    def test_validate_action_basic(self):
        """基础验证通过"""
        is_valid, msg = validate_action(self.player, self.drug, "ICU")
        assert is_valid is True
        assert msg == ""

    def test_validate_action_role_restricted(self):
        """角色无权"""
        player = Player(
            id="player2",
            name="测试药师2",
            role="clinical_pharmacist",
            department="ICU"
        )
        drug = Drug(
            id="vancomycin",
            name="万古霉素",
            category="glycopeptides",
            efficacy=0.9,
            resistance_pressure=0.2,
            cost=50.0,
            ddd=1.0
        )
        is_valid, msg = validate_action(player, drug, "ICU")
        assert is_valid is False
        assert "无处方权限" in msg

    def test_validate_action_contraindication(self):
        """科室禁忌"""
        drug = Drug(
            id="vancomycin",
            name="万古霉素",
            category="glycopeptides",
            efficacy=0.9,
            resistance_pressure=0.2,
            cost=50.0,
            ddd=1.0
        )
        # 科室主任角色可以开 vancomycin，但 ICU 禁忌
        player = Player(
            id="player3",
            name="测试主任",
            role="department_director",
            department="ICU"
        )
        is_valid, msg = validate_action(player, drug, "ICU")
        assert is_valid is False
        assert "科室禁忌" in msg

    def test_validate_all_actions(self):
        """批量验证"""
        drugs = [
            Drug(id="penicillin", name="青霉素", category="penicillins",
                 efficacy=0.8, resistance_pressure=0.1, cost=10.0, ddd=1.0),
            Drug(id="vancomycin", name="万古霉素", category="glycopeptides",
                 efficacy=0.9, resistance_pressure=0.2, cost=50.0, ddd=1.0),
        ]
        results = validate_all_actions(self.player, drugs, "ICU")
        assert results["penicillin"][0] is True
        assert results["vancomycin"][0] is False