import pytest
from antibi_sim.models import GameState, Player, Strain, Drug, Department
from antibi_sim.events import EventCard, EventDeck, EventType, TurnEngine, create_standard_deck
from antibi_sim.events.turn_engine import TurnPhase
from antibi_sim.engine import ResistanceCalculator


@pytest.fixture
def simple_game_state():
    """创建简单的游戏状态用于测试"""
    # 创建菌株
    strains = {
        "MRSA": Strain(
            id="MRSA",
            name="MRSA",
            full_name="耐甲氧西林金黄色葡萄球菌",
            strain_type="bacteria",
            resistance_rate=0.3,
            sensitivity={"drug1": 0.8, "drug2": 0.3}
        ),
        "ESBL": Strain(
            id="ESBL",
            name="ESBL",
            full_name="超广谱β-内酰胺酶菌",
            strain_type="bacteria",
            resistance_rate=0.2,
            sensitivity={"drug1": 0.5, "drug2": 0.6}
        )
    }

    # 创建药物
    drugs = {
        "drug1": Drug(
            id="drug1",
            name="青霉素",
            category="penicillin",
            efficacy=0.7,
            resistance_pressure=0.1,
            cost=10,
            ddd=1.0
        ),
        "drug2": Drug(
            id="drug2",
            name="万古霉素",
            category="glycopeptide",
            efficacy=0.9,
            resistance_pressure=0.05,
            cost=50,
            ddd=0.5
        )
    }

    # 创建科室
    departments = {
        "icu": Department(
            id="icu",
            name="ICU",
            initial_resistance_matrix={"MRSA": 0.3, "ESBL": 0.2},
            patient_load=50
        ),
        "resp": Department(
            id="resp",
            name="呼吸科",
            initial_resistance_matrix={"MRSA": 0.25, "ESBL": 0.15},
            patient_load=40
        )
    }

    # 创建玩家
    players = [
        Player(
            id="player1",
            name="临床药师",
            role="clinical_pharmacist",
            department="icu",
            score=0
        )
    ]

    game_state = GameState(
        players=players,
        strains=strains,
        departments=departments,
        drugs=drugs,
        current_round=0,
        max_rounds=10
    )

    return game_state


@pytest.fixture
def turn_engine(simple_game_state):
    """创建回合引擎用于测试"""
    calculator = ResistanceCalculator()
    return TurnEngine(
        game_state=simple_game_state,
        resistance_calculator=calculator,
        max_turns=10
    )


class TestEventCard:
    """EventCard类的测试"""

    def test_event_card_creation(self):
        """测试事件卡创建"""
        card = EventCard(
            id="test_1",
            type=EventType.PATIENT_ADMISSION,
            description="测试事件",
            effects={"key": "value"},
            probability=0.8
        )
        assert card.id == "test_1"
        assert card.type == EventType.PATIENT_ADMISSION
        assert card.description == "测试事件"
        assert card.effects == {"key": "value"}
        assert card.probability == 0.8

    def test_event_card_type_from_string(self):
        """测试从字符串创建事件类型"""
        card = EventCard(
            id="test_2",
            type="outbreak_warning",
            description="爆发预警"
        )
        assert card.type == EventType.OUTBREAK_WARNING


class TestEventDeck:
    """EventDeck类的测试"""

    def test_deck_creation(self):
        """测试卡组创建"""
        cards = [
            EventCard(id="1", type=EventType.PATIENT_ADMISSION, description="事件1"),
            EventCard(id="2", type=EventType.CULTURE_RESULT, description="事件2")
        ]
        deck = EventDeck(cards=cards)
        assert len(deck.cards) == 2
        assert len(deck.discard_pile) == 0

    def test_draw_cards(self):
        """测试抽卡"""
        cards = [
            EventCard(id=str(i), type=EventType.PATIENT_ADMISSION, description=f"事件{i}")
            for i in range(5)
        ]
        deck = EventDeck(cards=cards)
        drawn = deck.draw(2)
        assert len(drawn) == 2
        assert len(deck.cards) == 3
        assert len(deck.discard_pile) == 0

    def test_shuffle(self):
        """测试洗牌"""
        cards = [
            EventCard(id=str(i), type=EventType.PATIENT_ADMISSION, description=f"事件{i}")
            for i in range(10)
        ]
        deck = EventDeck(cards=cards)
        original_order = [c.id for c in deck.cards.copy()]
        deck.shuffle()
        # 洗牌后顺序应该不同（理论上可能相同，但概率极低）
        # 这里我们只测试shuffle不报错
        assert len(deck.cards) == 10

    def test_discard_and_resupply(self):
        """测试弃牌和补充"""
        cards = [
            EventCard(id=str(i), type=EventType.PATIENT_ADMISSION, description=f"事件{i}")
            for i in range(3)
        ]
        deck = EventDeck(cards=cards)

        # 抽2张
        drawn = deck.draw(2)
        assert len(drawn) == 2

        # 弃置1张
        deck.discard(drawn[0])
        assert len(deck.discard_pile) == 1
        assert len(deck.cards) == 1

        # 抽2张（卡组只有1张+弃牌堆1张=2张）
        drawn2 = deck.draw(2)
        assert len(drawn2) == 2
        assert len(deck.discard_pile) == 0  # 弃牌堆已补充到卡组


class TestTurnEngine:
    """TurnEngine类的测试"""

    def test_engine_initialization(self, turn_engine):
        """测试引擎初始化"""
        assert turn_engine.turn_number == 0
        assert turn_engine.max_turns == 10
        assert turn_engine.phase == TurnPhase.START

    def test_start_turn(self, turn_engine):
        """测试开始回合"""
        result = turn_engine.start_turn()
        assert result["turn"] == 1
        assert result["phase"] == "start"
        assert "departments" in result
        assert turn_engine.turn_number == 1

    def test_process_event_phase(self, turn_engine):
        """测试事件阶段"""
        turn_engine.start_turn()
        result = turn_engine.process_event_phase()
        assert result["turn"] == 1
        assert result["phase"] == "event"
        assert "events" in result
        assert len(result["events"]) == 1  # 抽取1张事件卡

    def test_process_player_action(self, turn_engine, simple_game_state):
        """测试处理玩家行动"""
        turn_engine.start_turn()
        turn_engine.process_event_phase()

        player = simple_game_state.players[0]
        drug = simple_game_state.drugs["drug1"]
        department = simple_game_state.departments["icu"]

        result = turn_engine.process_action(player, drug, department)
        assert result["turn"] == 1
        assert result["phase"] == "player_action"
        assert result["player_id"] == "player1"
        assert result["drug"] == "青霉素"
        assert result["department"] == "ICU"
        assert "resistance_changes" in result

    def test_resolve_turn(self, turn_engine, simple_game_state):
        """测试回合结算"""
        turn_engine.start_turn()
        turn_engine.process_event_phase()

        player = simple_game_state.players[0]
        drug = simple_game_state.drugs["drug1"]
        department = simple_game_state.departments["icu"]

        turn_engine.process_action(player, drug, department)
        result = turn_engine.resolve_turn()

        assert result["turn"] == 1
        assert result["phase"] == "resolution"
        assert "department_resistance" in result
        assert "mra_alerts" in result

    def test_end_turn(self, turn_engine, simple_game_state):
        """测试结束回合"""
        turn_engine.start_turn()
        turn_engine.process_event_phase()

        player = simple_game_state.players[0]
        drug = simple_game_state.drugs["drug1"]
        department = simple_game_state.departments["icu"]

        turn_engine.process_action(player, drug, department)
        result = turn_engine.end_turn()

        assert result["turn"] == 1
        assert result["phase"] == "end"
        assert turn_engine.game_state.current_round == 1
        assert len(turn_engine.game_state.history) == 1

    def test_run_full_turn(self, turn_engine, simple_game_state):
        """测试运行完整回合"""
        player = simple_game_state.players[0]
        drug = simple_game_state.drugs["drug1"]
        department = simple_game_state.departments["icu"]

        result = turn_engine.run_full_turn(player, drug, department)

        assert "turn_results" in result
        assert len(result["turn_results"]) == 5  # 5个阶段
        assert result["game_over"] == False
        assert turn_engine.turn_number == 1

    def test_game_over_by_turns(self, turn_engine, simple_game_state):
        """测试回合数达到上限游戏结束"""
        turn_engine.max_turns = 2

        for _ in range(2):
            turn_engine.start_turn()
            turn_engine.process_event_phase()
            turn_engine.end_turn()

        assert turn_engine.game_state.game_over == True

    def test_check_game_over(self, turn_engine):
        """测试游戏结束检查"""
        assert turn_engine.check_game_over() == False

        turn_engine.turn_number = 10
        turn_engine.max_turns = 10
        assert turn_engine.check_game_over() == True

    def test_current_state(self, turn_engine):
        """测试获取当前状态"""
        turn_engine.start_turn()
        state = turn_engine.get_current_state()

        assert state["turn_number"] == 1
        assert state["phase"] == "event"  # start_turn后进入event阶段
        assert state["max_turns"] == 10
        assert state["remaining_turns"] == 9
        assert state["event_deck_size"] > 0


class TestCreateStandardDeck:
    """create_standard_deck函数的测试"""

    def test_standard_deck_created(self):
        """测试标准卡组创建"""
        deck = create_standard_deck()
        assert len(deck.cards) > 0
        assert all(isinstance(c, EventCard) for c in deck.cards)

    def test_all_event_types_present(self):
        """测试所有事件类型都在卡组中"""
        deck = create_standard_deck()
        event_types = {c.type for c in deck.cards}
        assert EventType.PATIENT_ADMISSION in event_types
        assert EventType.CULTURE_RESULT in event_types
        assert EventType.OUTBREAK_WARNING in event_types
        assert EventType.POLICY_CHANGE in event_types


if __name__ == "__main__":
    pytest.main([__file__, "-v"])