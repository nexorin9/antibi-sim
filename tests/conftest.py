"""
测试配置和共享fixtures
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


import pytest
from antibi_sim.models import (
    Player, Strain, Drug, Department, Round, GameState
)


@pytest.fixture
def sample_player():
    """创建示例玩家"""
    return Player(
        id="player_1",
        name="测试药师",
        role="clinical_pharmacist",
        department="ICU"
    )


@pytest.fixture
def sample_strain():
    """创建示例菌株"""
    return Strain(
        id="MRSA",
        name="MRSA",
        full_name="耐甲氧西林金黄色葡萄球菌",
        strain_type="MRSA",
        resistance_rate=0.3,
        sensitivity={"drug_1": 0.8, "drug_2": 0.3}
    )


@pytest.fixture
def sample_drug():
    """创建示例药物"""
    return Drug(
        id="drug_1",
        name="万古霉素",
        category="glycopeptides",
        efficacy=0.9,
        resistance_pressure=0.05,
        cost=50.0,
        ddd=1.0,
        restricted_roles=["clinical_pharmacist", "department_director"],
        contraindications=[]
    )


@pytest.fixture
def sample_department():
    """创建示例科室"""
    return Department(
        id="ICU",
        name="重症医学科",
        initial_resistance_matrix={"MRSA": 0.3, "ESBL": 0.2, "CRE": 0.1},
        patient_load=1.5,
        infection_pressure=1.0
    )


@pytest.fixture
def sample_game_state():
    """创建示例游戏状态"""
    state = GameState(max_rounds=10)

    # 添加菌株
    state.add_strain(Strain(
        id="MRSA",
        name="MRSA",
        full_name="耐甲氧西林金黄色葡萄球菌",
        strain_type="MRSA",
        resistance_rate=0.3,
        initial_resistance_rate=0.3
    ))

    # 添加科室
    state.add_department(Department(
        id="ICU",
        name="重症医学科",
        initial_resistance_matrix={"MRSA": 0.3},
        patient_load=1.5
    ))

    # 添加药物
    state.add_drug(Drug(
        id="drug_1",
        name="万古霉素",
        category="glycopeptides"
    ))

    # 添加玩家
    state.add_player(Player(
        id="player_1",
        name="测试药师",
        role="clinical_pharmacist",
        department="ICU"
    ))

    return state
