"""
玩家决策日志系统

记录所有玩家操作，用于复盘和结果分析。
"""

import json
import csv
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ActionRecord:
    """玩家操作记录"""
    player_id: str
    drug_name: str
    department_name: str
    timestamp: str
    result: str
    round_number: int = 0
    ddd_used: float = 0.0
    rule_violations: List[str] = field(default_factory=list)
    resistance_change: float = 0.0


class DecisionLogger:
    """玩家决策日志记录器"""

    def __init__(self):
        self.records: List[ActionRecord] = []
        self.round_summaries: Dict[int, Dict[str, Any]] = {}

    def log_action(
        self,
        player_id: str,
        drug: str,
        department: str,
        timestamp: Optional[str] = None,
        result: str = "success",
        round_number: int = 0,
        ddd_used: float = 0.0,
        rule_violations: Optional[List[str]] = None,
        resistance_change: float = 0.0
    ) -> None:
        """记录玩家操作"""
        if timestamp is None:
            timestamp = datetime.now().isoformat()
        if rule_violations is None:
            rule_violations = []

        record = ActionRecord(
            player_id=player_id,
            drug_name=drug,
            department_name=department,
            timestamp=timestamp,
            result=result,
            round_number=round_number,
            ddd_used=ddd_used,
            rule_violations=rule_violations,
            resistance_change=resistance_change
        )
        self.records.append(record)

    def get_player_decision_history(self, player_id: str) -> List[ActionRecord]:
        """获取指定玩家的所有决策记录"""
        return [r for r in self.records if r.player_id == player_id]

    def get_round_summary(self, round_number: int) -> Dict[str, Any]:
        """获取指定回合的汇总信息"""
        round_records = [r for r in self.records if r.round_number == round_number]
        if not round_records:
            return {}

        total_ddd = sum(r.ddd_used for r in round_records)
        violations_count = sum(len(r.rule_violations) for r in round_records)
        drugs_used = set(r.drug_name for r in round_records)
        departments_used = set(r.department_name for r in round_records)

        return {
            "round_number": round_number,
            "total_actions": len(round_records),
            "total_ddd": round(total_ddd, 2),
            "rule_violations_count": violations_count,
            "drugs_used": list(drugs_used),
            "departments_used": list(departments_used),
            "players_acted": list(set(r.player_id for r in round_records))
        }

    def get_player_stats(self, player_id: str) -> Dict[str, Any]:
        """获取玩家的统计信息"""
        player_records = self.get_player_decision_history(player_id)
        if not player_records:
            return {}

        total_ddd = sum(r.ddd_used for r in player_records)
        violations_count = sum(len(r.rule_violations) for r in player_records)
        drugs_used = [r.drug_name for r in player_records]
        departments_used = [r.department_name for r in player_records]

        return {
            "player_id": player_id,
            "total_actions": len(player_records),
            "total_ddd": round(total_ddd, 2),
            "rule_violations_count": violations_count,
            "drugs_used_count": len(set(drugs_used)),
            "departments_visited": len(set(departments_used)),
            "success_rate": len([r for r in player_records if r.result == "success"]) / len(player_records) if player_records else 0
        }

    def export_to_json(self, filepath: str) -> None:
        """导出决策日志为JSON格式"""
        data = {
            "export_timestamp": datetime.now().isoformat(),
            "total_records": len(self.records),
            "records": [
                {
                    "player_id": r.player_id,
                    "drug_name": r.drug_name,
                    "department_name": r.department_name,
                    "timestamp": r.timestamp,
                    "result": r.result,
                    "round_number": r.round_number,
                    "ddd_used": r.ddd_used,
                    "rule_violations": r.rule_violations,
                    "resistance_change": r.resistance_change
                }
                for r in self.records
            ]
        }
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def export_to_csv(self, filepath: str) -> None:
        """导出决策日志为CSV格式"""
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                "player_id", "drug_name", "department_name", "timestamp",
                "result", "round_number", "ddd_used", "rule_violations", "resistance_change"
            ])
            for r in self.records:
                writer.writerow([
                    r.player_id,
                    r.drug_name,
                    r.department_name,
                    r.timestamp,
                    r.result,
                    r.round_number,
                    r.ddd_used,
                    "; ".join(r.rule_violations),
                    r.resistance_change
                ])

    def get_all_records(self) -> List[ActionRecord]:
        """获取所有记录"""
        return self.records

    def clear(self) -> None:
        """清空所有记录"""
        self.records.clear()
        self.round_summaries.clear()

    def load_from_json(self, filepath: str) -> None:
        """从JSON文件加载日志"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.records = [
            ActionRecord(
                player_id=r["player_id"],
                drug_name=r["drug_name"],
                department_name=r["department_name"],
                timestamp=r["timestamp"],
                result=r["result"],
                round_number=r.get("round_number", 0),
                ddd_used=r.get("ddd_used", 0.0),
                rule_violations=r.get("rule_violations", []),
                resistance_change=r.get("resistance_change", 0.0)
            )
            for r in data.get("records", [])
        ]