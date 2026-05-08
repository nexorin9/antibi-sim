"""
数据模型单元测试
"""

import pytest
from antibi_sim.models import (
    Player, Strain, Drug, Department, Round, GameState
)


class TestPlayer:
    """Player类测试"""

    def test_create_player(self):
        """测试玩家创建"""
        player = Player(
            id="player_1",
            name="测试药师",
            role="clinical_pharmacist",
            department="ICU"
        )
        assert player.id == "player_1"
        assert player.name == "测试药师"
        assert player.role == "clinical_pharmacist"
        assert player.department == "ICU"
        assert player.score == 0.0
        assert player.ddd_used == 0.0
        assert player.prescription_history == []

    def test_invalid_role(self):
        """测试无效角色"""
        with pytest.raises(ValueError):
            Player(
                id="player_1",
                name="测试",
                role="invalid_role",
                department="ICU"
            )

    def test_add_prescription(self, sample_player):
        """测试添加处方"""
        sample_player.add_prescription("drug_1", "ICU", 1.0)
        assert len(sample_player.prescription_history) == 1
        assert sample_player.ddd_used == 1.0

    def test_reset_player(self, sample_player):
        """测试重置玩家"""
        sample_player.add_prescription("drug_1", "ICU", 1.0)
        sample_player.score = 50.0
        sample_player.reset()
        assert sample_player.score == 0.0
        assert sample_player.ddd_used == 0.0
        assert sample_player.prescription_history == []


class TestStrain:
    """Strain类测试"""

    def test_create_strain(self):
        """测试菌株创建"""
        strain = Strain(
            id="MRSA",
            name="MRSA",
            full_name="耐甲氧西林金黄色葡萄球菌",
            strain_type="MRSA",
            resistance_rate=0.3,
            sensitivity={"drug_1": 0.8}
        )
        assert strain.id == "MRSA"
        assert strain.resistance_rate == 0.3
        assert strain.initial_resistance_rate == 0.0  # 未设置，默认为0

    def test_invalid_resistance_rate(self):
        """测试无效耐药率"""
        with pytest.raises(ValueError):
            Strain(
                id="MRSA",
                name="MRSA",
                full_name="耐甲氧西林金黄色葡萄球菌",
                strain_type="MRSA",
                resistance_rate=1.5  # 无效值
            )

    def test_update_resistance(self, sample_strain):
        """测试更新耐药率"""
        sample_strain.update_resistance(0.5)
        assert sample_strain.resistance_rate == 0.5

    def test_get_sensitivity(self, sample_strain):
        """测试获取敏感度"""
        assert sample_strain.get_sensitivity("drug_1") == 0.8
        assert sample_strain.get_sensitivity("unknown_drug") == 0.5  # 默认值

    def test_reset_strain(self, sample_strain):
        """测试重置菌株"""
        sample_strain.initial_resistance_rate = 0.3
        sample_strain.update_resistance(0.6)
        sample_strain.reset()
        assert sample_strain.resistance_rate == 0.3


class TestDrug:
    """Drug类测试"""

    def test_create_drug(self):
        """测试药物创建"""
        drug = Drug(
            id="drug_1",
            name="万古霉素",
            category="glycopeptides",
            efficacy=0.9,
            resistance_pressure=0.05,
            cost=50.0
        )
        assert drug.id == "drug_1"
        assert drug.name == "万古霉素"
        assert drug.efficacy == 0.9

    def test_invalid_efficacy(self):
        """测试无效疗效值"""
        with pytest.raises(ValueError):
            Drug(
                id="drug_1",
                name="测试",
                category="test",
                efficacy=1.5  # 无效值
            )

    def test_can_prescribe(self, sample_drug):
        """测试处方权限检查"""
        # 角色在 restricted_roles 中，且科室不在 contraindications 中，允许处方
        can_prescribe, reason = sample_drug.can_prescribe("clinical_pharmacist", "ICU")
        assert can_prescribe is True

        # 测试禁忌科室
        drug_with_contra = Drug(
            id="drug_2",
            name="测试药",
            category="test",
            restricted_roles=["clinical_pharmacist"],
            contraindications=["ICU"]
        )
        can_prescribe, reason = drug_with_contra.can_prescribe("clinical_pharmacist", "ICU")
        assert can_prescribe is False


class TestDepartment:
    """Department类测试"""

    def test_create_department(self):
        """测试科室创建"""
        dept = Department(
            id="ICU",
            name="重症医学科",
            initial_resistance_matrix={"MRSA": 0.3},
            patient_load=1.5
        )
        assert dept.id == "ICU"
        assert dept.patient_load == 1.5
        assert dept.current_resistance_matrix == {"MRSA": 0.3}

    def test_update_resistance_rate(self, sample_department):
        """测试更新耐药率"""
        sample_department.update_resistance_rate("MRSA", 0.5)
        assert sample_department.get_resistance_rate("MRSA") == 0.5

    def test_get_average_resistance(self, sample_department):
        """测试获取平均耐药率"""
        avg = sample_department.get_average_resistance()
        assert abs(avg - 0.2) < 0.001  # (0.3+0.2+0.1)/3 = 0.2


class TestRound:
    """Round类测试"""

    def test_create_round(self):
        """测试回合创建"""
        round_obj = Round(round_number=1)
        assert round_obj.round_number == 1
        assert round_obj.events == []
        assert round_obj.player_actions == []

    def test_add_player_action(self, sample_round):
        """测试添加玩家操作"""
        action = {"drug_id": "drug_1", "department_id": "ICU"}
        sample_round.add_player_action("player_1", action)
        assert len(sample_round.player_actions) == 1

    def test_add_resistance_change(self, sample_round):
        """测试添加耐药率变化"""
        sample_round.add_resistance_change("ICU", "MRSA", 0.05)
        assert sample_round.resistance_changes["ICU"]["MRSA"] == 0.05


class TestGameState:
    """GameState类测试"""

    def test_create_game_state(self):
        """测试游戏状态创建"""
        state = GameState(max_rounds=10)
        assert state.max_rounds == 10
        assert state.current_round == 0
        assert state.game_over is False

    def test_add_entities(self, sample_game_state):
        """测试添加实体"""
        assert len(sample_game_state.players) == 1
        assert len(sample_game_state.strains) == 1
        assert len(sample_game_state.departments) == 1
        assert len(sample_game_state.drugs) == 1

    def test_next_round(self, sample_game_state):
        """测试下一回合"""
        round_obj = sample_game_state.next_round()
        assert round_obj.round_number == 1
        assert sample_game_state.current_round == 1
        assert len(sample_game_state.history) == 1

    def test_get_player_by_id(self, sample_game_state):
        """测试获取玩家"""
        player = sample_game_state.get_player_by_id("player_1")
        assert player is not None
        assert player.id == "player_1"

        unknown = sample_game_state.get_player_by_id("nonexistent")
        assert unknown is None

    def test_reset_game_state(self, sample_game_state):
        """测试重置游戏状态"""
        sample_game_state.next_round()
        sample_game_state.game_over = True
        sample_game_state.reset()
        assert sample_game_state.current_round == 0
        assert sample_game_state.game_over is False

    def test_check_game_over_by_rounds(self, sample_game_state):
        """测试回合数结束判定"""
        sample_game_state.max_rounds = 2
        sample_game_state.next_round()
        sample_game_state.next_round()
        assert sample_game_state.check_game_over() is True
        assert sample_game_state.game_over is True

    def test_to_dict(self, sample_game_state):
        """测试序列化"""
        data = sample_game_state.to_dict()
        assert "current_round" in data
        assert "max_rounds" in data
        assert "players" in data


# 为sample_round fixture
@pytest.fixture
def sample_round():
    """创建示例回合"""
    return Round(round_number=1)
