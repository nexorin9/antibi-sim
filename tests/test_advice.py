"""单元测试：处方建议器"""
import pytest
from antibi_sim.advice import PrescriptionAdvisor
from antibi_sim.advice.prescription_advisor import AdviceResult
from antibi_sim.models import Drug, Strain, Department, GameState, Player


class TestPrescriptionAdvisor:
    """PrescriptionAdvisor 单元测试"""

    def test_init(self):
        """测试初始化"""
        advisor = PrescriptionAdvisor()
        assert advisor._history_cache == []

    def test_analyze_history_empty(self):
        """测试空历史分析"""
        advisor = PrescriptionAdvisor()
        result = advisor.analyze_history([])
        assert result['total_prescriptions'] == 0
        assert result['drug_usage_count'] == {}
        assert result['department_usage'] == {}

    def test_analyze_history_with_data(self):
        """测试带数据的历史分析"""
        advisor = PrescriptionAdvisor()
        player = Player(
            id='p1', name='测试药师', role='clinical_pharmacist',
            department='ICU', score=0, ddd_used=0,
            prescription_history=[
                {'drug_name': '青霉素', 'department': 'ICU'},
                {'drug_name': '头孢', 'department': 'ICU'},
            ]
        )
        state = GameState(
            players=[player],
            strains=[],
            departments=[],
            drugs=[],
            current_round=1,
            history=[],
            max_rounds=10,
            game_over=False
        )
        result = advisor.analyze_history([state])
        assert result['total_prescriptions'] == 2
        assert result['drug_usage_count']['青霉素'] == 1
        assert result['drug_usage_count']['头孢'] == 1
        assert result['department_usage']['ICU'] == 2

    def test_suggest_drug_low_resistance(self):
        """测试低耐药率建议"""
        advisor = PrescriptionAdvisor()
        matrix = {'MRSA': 0.2, 'ESBL': 0.5}
        suggestions = advisor.suggest_drug({}, matrix)
        assert len(suggestions) == 2
        assert suggestions[0].confidence > suggestions[1].confidence

    def test_suggest_drug_high_resistance(self):
        """测试高耐药率建议"""
        advisor = PrescriptionAdvisor()
        matrix = {'MRSA': 0.8, 'ESBL': 0.9}
        suggestions = advisor.suggest_drug({}, matrix)
        assert all(s.confidence < 0.3 for s in suggestions)

    def test_explain_advice(self):
        """测试建议解释生成"""
        advisor = PrescriptionAdvisor()
        advice = AdviceResult(
            drug=None,
            confidence=0.8,
            reason='测试理由',
            alternative_drugs=[]
        )
        result = advisor.explain_advice(advice)
        assert '测试理由' in result

    def test_advice_confidence_score(self):
        """测试置信度评分"""
        advisor = PrescriptionAdvisor()
        advice = AdviceResult(
            drug=None, confidence=0.75, reason='test', alternative_drugs=[]
        )
        assert advisor.advice_confidence_score(advice) == 0.75

    def test_analyze_history_multiple_rounds(self):
        """测试多回合历史分析"""
        advisor = PrescriptionAdvisor()
        player = Player(
            id='p1', name='药师', role='clinical_pharmacist',
            department='ICU', score=0, ddd_used=0,
            prescription_history=[
                {'drug_name': '青霉素', 'department': 'ICU'},
            ]
        )
        state1 = GameState(
            players=[player], strains=[], departments=[], drugs=[],
            current_round=1, history=[], max_rounds=10, game_over=False
        )
        player2 = Player(
            id='p1', name='药师', role='clinical_pharmacist',
            department='ICU', score=0, ddd_used=0,
            prescription_history=[
                {'drug_name': '头孢', 'department': 'ICU'},
                {'drug_name': '青霉素', 'department': 'ICU'},
            ]
        )
        state2 = GameState(
            players=[player2], strains=[], departments=[], drugs=[],
            current_round=2, history=[state1], max_rounds=10, game_over=False
        )
        result = advisor.analyze_history([state1, state2])
        assert result['total_prescriptions'] == 3
        assert result['drug_usage_count']['青霉素'] == 2
        assert result['drug_usage_count']['头孢'] == 1