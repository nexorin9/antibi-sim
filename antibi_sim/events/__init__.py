from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum
import random


class EventType(Enum):
    """事件类型枚举"""
    PATIENT_ADMISSION = "patient_admission"  # 患者入院
    CULTURE_RESULT = "culture_result"        # 培养结果
    OUTBREAK_WARNING = "outbreak_warning"    # 爆发预警
    POLICY_CHANGE = "policy_change"         # 政策调整
    RESISTANCE_ALERT = "resistance_alert"    # 耐药警告
    TRANSFER = "transfer"                   # 患者转科


@dataclass
class EventCard:
    """事件卡类

    表示游戏中的随机事件，如患者入院、培养结果、爆发预警等。
    """
    id: str
    type: EventType
    description: str
    effects: Dict[str, Any] = field(default_factory=dict)
    probability: float = 1.0
    department_id: Optional[str] = None
    strain_id: Optional[str] = None

    def __post_init__(self):
        if isinstance(self.type, str):
            self.type = EventType(self.type)

    def apply(self, game_state) -> Dict[str, Any]:
        """应用事件效果到游戏状态

        Args:
            game_state: 当前游戏状态

        Returns:
            事件结果描述
        """
        result = {"event_id": self.id, "type": self.type.value, "description": self.description}

        if self.type == EventType.PATIENT_ADMISSION:
            # 患者入院事件：增加科室患者负荷
            if self.department_id and self.department_id in game_state.departments:
                dept = game_state.departments[self.department_id]
                dept.patient_load = min(dept.patient_load * 1.1, 100)  # 最多100
                result["effect"] = f"{dept.name} 患者负荷增加10%"

        elif self.type == EventType.OUTBREAK_WARNING:
            # 爆发预警事件：提高爆发风险
            if self.department_id and self.department_id in game_state.departments:
                dept = game_state.departments[self.department_id]
                dept.infection_pressure = min(dept.infection_pressure + 0.1, 1.0)
                result["effect"] = f"{dept.name} 感染压力增加"

        elif self.type == EventType.RESISTANCE_ALERT:
            # 耐药警告事件：提示某菌株耐药率上升
            if self.strain_id:
                result["effect"] = f"菌株 {self.strain_id} 耐药率异常"

        elif self.type == EventType.TRANSFER:
            # 患者转科事件：菌株跨科室传播
            if self.effects.get("source_dept") and self.effects.get("target_dept"):
                source = game_state.departments.get(self.effects["source_dept"])
                target = game_state.departments.get(self.effects["target_dept"])
                if source and target:
                    result["effect"] = f"{source.name} → {target.name} 发生菌株传播"

        return result


@dataclass
class EventDeck:
    """事件卡组

    管理和抽取事件卡的卡组。
    """
    cards: List[EventCard] = field(default_factory=list)
    discard_pile: List[EventCard] = field(default_factory=list)

    def shuffle(self):
        """洗牌"""
        random.shuffle(self.cards)

    def draw(self, count: int = 1) -> List[EventCard]:
        """抽取事件卡

        Args:
            count: 抽取数量

        Returns:
            抽取的事件卡列表
        """
        if len(self.cards) < count:
            # 如果卡组不够，将弃牌堆洗牌后加入
            self.cards.extend(self.discard_pile)
            self.discard_pile.clear()
            self.shuffle()

        drawn = self.cards[:count]
        self.cards = self.cards[count:]
        return drawn

    def discard(self, card: EventCard):
        """弃置事件卡

        Args:
            card: 弃置的事件卡
        """
        self.discard_pile.append(card)

    def add_card(self, card: EventCard):
        """添加事件卡到卡组

        Args:
            card: 添加的事件卡
        """
        self.cards.append(card)

    def add_cards(self, cards: List[EventCard]):
        """批量添加事件卡

        Args:
            cards: 添加的事件卡列表
        """
        self.cards.extend(cards)


def create_standard_deck() -> EventDeck:
    """创建标准事件卡组

    Returns:
        包含标准事件的事件卡组
    """
    cards = [
        # 患者入院事件
        EventCard(
            id="evt_admission_1",
            type=EventType.PATIENT_ADMISSION,
            description="急诊收治一名重症感染患者",
            effects={"severity": "critical"},
            probability=0.8,
            department_id="icu"
        ),
        EventCard(
            id="evt_admission_2",
            type=EventType.PATIENT_ADMISSION,
            description="普通病房新入院患者",
            effects={"severity": "mild"},
            probability=1.0
        ),
        # 培养结果事件
        EventCard(
            id="evt_culture_1",
            type=EventType.CULTURE_RESULT,
            description="培养结果显示MRSA阳性",
            effects={"strain": "MRSA"},
            probability=0.7,
            strain_id="MRSA"
        ),
        EventCard(
            id="evt_culture_2",
            type=EventType.CULTURE_RESULT,
            description="培养结果显示ESBL阳性",
            effects={"strain": "ESBL"},
            probability=0.6,
            strain_id="ESBL"
        ),
        # 爆发预警事件
        EventCard(
            id="evt_outbreak_1",
            type=EventType.OUTBREAK_WARNING,
            description="ICU病房耐药菌爆发预警",
            effects={"risk_level": "high"},
            probability=0.4,
            department_id="icu"
        ),
        EventCard(
            id="evt_outbreak_2",
            type=EventType.OUTBREAK_WARNING,
            description="呼吸科病房感染压力升高",
            effects={"risk_level": "medium"},
            probability=0.5,
            department_id="respiratory"
        ),
        # 政策调整事件
        EventCard(
            id="evt_policy_1",
            type=EventType.POLICY_CHANGE,
            description="医院更新抗菌药物使用管理规定",
            effects={"restriction_level": 1},
            probability=0.3
        ),
        # 耐药警告事件
        EventCard(
            id="evt_resistance_1",
            type=EventType.RESISTANCE_ALERT,
            description="监测到某菌株耐药率显著上升",
            effects={"threshold": 0.5},
            probability=0.6
        ),
        # 转科事件
        EventCard(
            id="evt_transfer_1",
            type=EventType.TRANSFER,
            description="ICU患者转至普通病房",
            effects={"source_dept": "icu", "target_dept": "surgery"},
            probability=0.5
        ),
    ]

    deck = EventDeck(cards=cards)
    deck.shuffle()
    return deck


def draw_event(deck: EventDeck, count: int = 1) -> List[EventCard]:
    """抽取事件卡的便捷函数

    Args:
        deck: 事件卡组
        count: 抽取数量

    Returns:
        抽取的事件卡列表
    """
    return deck.draw(count)


def apply_event(event: EventCard, game_state) -> Dict[str, Any]:
    """应用事件的便捷函数

    Args:
        event: 事件卡
        game_state: 当前游戏状态

    Returns:
        事件结果描述
    """
    return event.apply(game_state)


# 导出 TurnEngine（放在文件末尾避免循环导入问题）
from antibi_sim.events.turn_engine import TurnEngine