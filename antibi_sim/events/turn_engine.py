from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Callable, TYPE_CHECKING
from enum import Enum

if TYPE_CHECKING:
    from antibi_sim.models import GameState, Player, Department, Drug
    from antibi_sim.engine import ResistanceCalculator

# Import EventType and EventCard at module level for use in methods
from antibi_sim.events import EventType


class TurnPhase(Enum):
    """回合阶段枚举"""
    START = "start"           # 回合开始
    EVENT = "event"           # 事件阶段
    PLAYER_ACTION = "player_action"  # 玩家行动
    RESOLUTION = "resolution" # 结算阶段
    END = "end"              # 回合结束


def _create_default_deck():
    """延迟创建默认卡组，避免循环导入"""
    from antibi_sim.events import EventDeck, create_standard_deck
    return create_standard_deck()


@dataclass
class TurnEngine:
    """回合引擎类

    管理游戏回合循环：发牌→玩家决策→结算→回合结束。
    """
    game_state: "GameState"
    resistance_calculator: "ResistanceCalculator"
    event_deck: "EventDeck" = field(default_factory=_create_default_deck)
    turn_number: int = 0
    max_turns: int = 10
    time_limit: Optional[int] = None  # 可选的回合时间限制（秒）
    _phase: TurnPhase = TurnPhase.START

    def __post_init__(self):
        # 延迟导入避免循环依赖
        from antibi_sim.events import EventCard, EventDeck, EventType, create_standard_deck
        if self.event_deck is None:
            self.event_deck = create_standard_deck()

    @property
    def phase(self) -> TurnPhase:
        """当前阶段"""
        return self._phase

    def start_turn(self) -> Dict[str, Any]:
        """开始回合

        Returns:
            回合开始信息
        """
        self.turn_number += 1
        self._phase = TurnPhase.START

        result = {
            "turn": self.turn_number,
            "phase": self.phase.value,
            "message": f"第 {self.turn_number} 回合开始",
            "departments": {}
        }

        # 更新科室状态
        for dept in self.game_state.departments.values():
            # 基础感染压力自然衰减
            dept.infection_pressure = max(dept.infection_pressure * 0.95, 0.0)
            result["departments"][dept.id] = {
                "name": dept.name,
                "infection_pressure": dept.infection_pressure,
                "patient_load": dept.patient_load
            }

        self._phase = TurnPhase.EVENT
        return result

    def process_event_phase(self) -> Dict[str, Any]:
        """处理事件阶段

        抽取并应用事件。

        Returns:
            事件处理结果
        """
        if self._phase != TurnPhase.EVENT:
            raise ValueError(f"当前阶段是 {self._phase}，不是 EVENT 阶段")

        # 抽取1张事件卡
        events = self.event_deck.draw(1)
        event_results = []

        for event in events:
            result = event.apply(self.game_state)
            event_results.append(result)
            # 事件卡加入弃牌堆
            self.event_deck.discard(event)

        # 如果有爆发预警事件，设置相关科室的爆发标志
        for event in events:
            if event.type == EventType.OUTBREAK_WARNING and event.department_id:
                for dept in self.game_state.departments.values():
                    if dept.id == event.department_id:
                        dept.outbreak_occurred = True

        return {
            "turn": self.turn_number,
            "phase": "event",
            "events": event_results,
            "message": f"事件阶段：{'、'.join([e['description'] for e in event_results])}"
        }

    def process_action(self, player: "Player", drug: "Drug", department: "Department") -> Dict[str, Any]:
        """处理玩家行动

        Args:
            player: 玩家对象
            drug: 使用的药物
            department: 目标科室

        Returns:
            行动结果
        """
        if self._phase not in [TurnPhase.EVENT, TurnPhase.PLAYER_ACTION]:
            raise ValueError(f"当前阶段是 {self._phase}，不能进行玩家行动")

        self._phase = TurnPhase.PLAYER_ACTION

        # 记录玩家用药
        player.prescription_history.append({
            "turn": self.turn_number,
            "drug_id": drug.id,
            "department_id": department.id,
            "ddd": drug.ddd
        })
        player.ddd_used += drug.ddd

        # 计算耐药率变化
        strain_sensitivity_map = {}
        for strain in self.game_state.strains.values():
            sensitivity = strain.sensitivity.get(drug.id, 0.5)
            strain_sensitivity_map[strain.id] = {drug.id: sensitivity}

        changes = self.resistance_calculator.calculate_resistance_change(
            department, [(drug, 1)], strain_sensitivity_map
        )

        # 应用变化
        self.resistance_calculator.apply_resistance_change(department, changes)

        # 更新得分
        # 合理用药增加分数，滥用减少分数
        if drug.id in department.restrictions.get("restricted", []):
            player.score -= 10
        else:
            player.score += 5

        return {
            "turn": self.turn_number,
            "phase": "player_action",
            "player_id": player.id,
            "drug": drug.name,
            "department": department.name,
            "resistance_changes": changes,
            "player_score": player.score,
            "message": f"{player.name} 在 {department.name} 使用了 {drug.name}"
        }

    def resolve_turn(self) -> Dict[str, Any]:
        """回合结算

        Returns:
            结算结果
        """
        if self._phase != TurnPhase.PLAYER_ACTION:
            raise ValueError(f"当前阶段是 {self._phase}，需要先执行玩家行动")

        self._phase = TurnPhase.RESOLUTION

        result = {
            "turn": self.turn_number,
            "phase": "resolution",
            "department_resistance": {},
            "mra_alerts": [],
            "message": "回合结算"
        }

        # 检查各科室耐药率
        for dept in self.game_state.departments.values():
            result["department_resistance"][dept.id] = {}
            for strain_id, rate in dept.current_resistance_matrix.items():
                strain = self.game_state.strains.get(strain_id)
                if strain:
                    result["department_resistance"][dept.id][strain_id] = rate

            # MRA分析
            mra_result = self.resistance_calculator.MRA_analysis(dept)
            if mra_result["is_high_risk"]:
                result["mra_alerts"].append({
                    "department": dept.name,
                    "resistant_strains": mra_result["mra_strains"]
                })

        return result

    def end_turn(self) -> Dict[str, Any]:
        """结束回合

        Returns:
            回合结束信息
        """
        self._phase = TurnPhase.END

        # 记录回合历史
        round_record = {
            "turn": self.turn_number,
            "departments": {}
        }
        for dept in self.game_state.departments.values():
            round_record["departments"][dept.id] = {
                "resistance_matrix": dept.current_resistance_matrix.copy(),
                "infection_pressure": dept.infection_pressure,
                "patient_load": dept.patient_load
            }

        self.game_state.history.append(round_record)
        self.game_state.current_round = self.turn_number

        # 检查游戏结束条件
        game_over = self.check_game_over()

        result = {
            "turn": self.turn_number,
            "phase": "end",
            "message": f"第 {self.turn_number} 回合结束",
            "game_over": game_over
        }

        # 重置阶段为下一回合做准备
        self._phase = TurnPhase.START

        return result

    def check_game_over(self) -> bool:
        """检查游戏是否结束

        Returns:
            游戏是否结束
        """
        # 回合数达到上限
        if self.turn_number >= self.max_turns:
            self.game_state.game_over = True
            return True

        # 任意科室耐药率超过阈值
        threshold = 0.8  # 80%耐药率阈值
        for dept in self.game_state.departments.values():
            for rate in dept.current_resistance_matrix.values():
                if rate >= threshold:
                    self.game_state.game_over = True
                    return True

        return False

    def run_full_turn(self, player: Optional["Player"] = None,
                      drug: Optional["Drug"] = None,
                      department: Optional["Department"] = None) -> Dict[str, Any]:
        """运行完整回合

        执行：开始→事件→玩家行动→结算→结束。

        Args:
            player: 玩家对象（可选）
            drug: 使用的药物（可选）
            department: 目标科室（可选）

        Returns:
            完整回合结果
        """
        results = []

        # 开始回合
        results.append(self.start_turn())

        # 事件阶段
        results.append(self.process_event_phase())

        # 玩家行动（如果提供了行动参数）
        if player and drug and department:
            results.append(self.process_action(player, drug, department))

        # 结算
        results.append(self.resolve_turn())

        # 结束回合
        results.append(self.end_turn())

        return {
            "turn_results": results,
            "game_over": self.game_state.game_over
        }

    def get_current_state(self) -> Dict[str, Any]:
        """获取当前回合状态

        Returns:
            当前状态信息
        """
        return {
            "turn_number": self.turn_number,
            "phase": self._phase.value,
            "max_turns": self.max_turns,
            "remaining_turns": self.max_turns - self.turn_number,
            "event_deck_size": len(self.event_deck.cards),
            "discard_pile_size": len(self.event_deck.discard_pile)
        }