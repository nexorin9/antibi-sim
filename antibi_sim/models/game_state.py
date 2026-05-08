"""
游戏状态数据模型
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from .player import Player
from .strain import Strain
from .drug import Drug
from .department import Department
from .round import Round


@dataclass
class GameState:
    """游戏状态类

    Attributes:
        players: 玩家列表
        strains: 菌株列表 {strain_id: Strain}
        departments: 科室列表 {department_id: Department}
        drugs: 药物列表 {drug_id: Drug}
        current_round: 当前回合编号
        history: 历史回合记录
        max_rounds: 最大回合数
        game_over: 游戏是否结束
        winner: 获胜者（如果有）
        difficulty: 游戏难度
        multiplayer_mode: 是否多人模式
        tutorial_mode: 是否教程模式
    """
    players: List[Player] = field(default_factory=list)
    strains: Dict[str, Strain] = field(default_factory=dict)
    departments: Dict[str, Department] = field(default_factory=dict)
    drugs: Dict[str, Drug] = field(default_factory=dict)
    current_round: int = 0
    history: List[Round] = field(default_factory=list)
    max_rounds: int = 10
    game_over: bool = False
    winner: Optional[str] = None
    difficulty: str = "normal"  # easy, normal, hard
    multiplayer_mode: bool = False
    tutorial_mode: bool = False

    def add_player(self, player: Player):
        """添加玩家"""
        self.players.append(player)

    def add_strain(self, strain: Strain):
        """添加菌株"""
        self.strains[strain.id] = strain

    def add_department(self, department: Department):
        """添加科室"""
        self.departments[department.id] = department

    def add_drug(self, drug: Drug):
        """添加药物"""
        self.drugs[drug.id] = drug

    def next_round(self) -> Round:
        """进入下一回合"""
        self.current_round += 1
        new_round = Round(round_number=self.current_round)
        self.history.append(new_round)
        return new_round

    def check_game_over(self) -> bool:
        """检查游戏是否结束"""
        # 回合数达到上限
        if self.current_round >= self.max_rounds:
            self.game_over = True
            return True

        # 耐药率超过阈值（游戏失败条件）
        for dept in self.departments.values():
            for strain_id, rate in dept.current_resistance_matrix.items():
                if rate >= 1.0:  # 耐药率100%判定为失败
                    self.game_over = True
                    self.winner = None
                    return True

        return False

    def calculate_scores(self):
        """计算所有玩家得分"""
        for player in self.players:
            score = 0.0

            # 根据有效处方数量计分
            effective_prescriptions = len(player.prescription_history)
            score += effective_prescriptions * 10

            # 根据DDD使用合理性计分（略超阈值扣分）
            if player.ddd_used > 50:  # 假设阈值50
                score -= (player.ddd_used - 50) * 0.5

            # 根据科室平均耐药率计分（耐药率越低越好）
            dept = self.departments.get(player.department)
            if dept:
                avg_resistance = dept.get_average_resistance()
                score += (1.0 - avg_resistance) * 100

            player.score = max(0, score)

    def get_player_by_id(self, player_id: str) -> Optional[Player]:
        """根据ID获取玩家"""
        for player in self.players:
            if player.id == player_id:
                return player
        return None

    def reset(self):
        """重置游戏状态"""
        self.current_round = 0
        self.history = []
        self.game_over = False
        self.winner = None

        # 重置所有菌株和科室的耐药率
        for strain in self.strains.values():
            strain.reset()
        for department in self.departments.values():
            department.reset()
        for player in self.players:
            player.reset()

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "current_round": self.current_round,
            "max_rounds": self.max_rounds,
            "game_over": self.game_over,
            "winner": self.winner,
            "difficulty": self.difficulty,
            "multiplayer_mode": self.multiplayer_mode,
            "tutorial_mode": self.tutorial_mode,
            "players": [
                {
                    "id": p.id,
                    "name": p.name,
                    "role": p.role,
                    "department": p.department,
                    "score": p.score,
                    "ddd_used": p.ddd_used
                }
                for p in self.players
            ]
        }
