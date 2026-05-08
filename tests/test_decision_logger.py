"""
玩家决策日志系统 - 单元测试
"""

import json
import csv
import tempfile
import pytest
from pathlib import Path
from antibi_sim.logging import DecisionLogger


class TestDecisionLogger:
    """DecisionLogger 测试类"""

    def setup_method(self):
        """每个测试方法前的初始化"""
        self.logger = DecisionLogger()

    def test_log_action_basic(self):
        """测试基本操作记录"""
        self.logger.log_action(
            player_id="player_1",
            drug="青霉素",
            department="ICU",
            result="success",
            round_number=1,
            ddd_used=1.5
        )
        assert len(self.logger.records) == 1
        record = self.logger.records[0]
        assert record.player_id == "player_1"
        assert record.drug_name == "青霉素"
        assert record.department_name == "ICU"
        assert record.round_number == 1
        assert record.ddd_used == 1.5
        assert record.result == "success"

    def test_log_action_with_violations(self):
        """测试带违规记录的操作"""
        self.logger.log_action(
            player_id="player_1",
            drug="万古霉素",
            department="呼吸科",
            result="rejected",
            round_number=2,
            ddd_used=2.0,
            rule_violations=["DDD超限", "权限不足"]
        )
        assert len(self.logger.records) == 1
        record = self.logger.records[0]
        assert len(record.rule_violations) == 2
        assert "DDD超限" in record.rule_violations
        assert "权限不足" in record.rule_violations

    def test_log_action_auto_timestamp(self):
        """测试自动时间戳"""
        self.logger.log_action(
            player_id="player_1",
            drug="头孢",
            department="肝胆外科"
        )
        record = self.logger.records[0]
        assert record.timestamp is not None
        assert record.timestamp != ""

    def test_get_player_decision_history(self):
        """测试获取玩家历史记录"""
        self.logger.log_action("player_1", "青霉素", "ICU", round_number=1)
        self.logger.log_action("player_1", "头孢", "呼吸科", round_number=2)
        self.logger.log_action("player_2", "万古霉素", "ICU", round_number=1)

        history = self.logger.get_player_decision_history("player_1")
        assert len(history) == 2
        assert all(r.player_id == "player_1" for r in history)

    def test_get_player_decision_history_empty(self):
        """测试不存在的玩家历史"""
        history = self.logger.get_player_decision_history("non_existent")
        assert len(history) == 0

    def test_get_round_summary(self):
        """测试回合汇总"""
        self.logger.log_action("player_1", "青霉素", "ICU", round_number=1, ddd_used=1.0)
        self.logger.log_action("player_2", "头孢", "呼吸科", round_number=1, ddd_used=0.5)
        self.logger.log_action("player_1", "万古霉素", "ICU", round_number=2, ddd_used=2.0)

        summary = self.logger.get_round_summary(1)
        assert summary["round_number"] == 1
        assert summary["total_actions"] == 2
        assert summary["total_ddd"] == 1.5
        assert "player_1" in summary["players_acted"]
        assert "player_2" in summary["players_acted"]

    def test_get_round_summary_empty(self):
        """测试不存在的回合汇总"""
        summary = self.logger.get_round_summary(99)
        assert summary == {}

    def test_get_player_stats(self):
        """测试玩家统计"""
        self.logger.log_action("player_1", "青霉素", "ICU", result="success", ddd_used=1.0)
        self.logger.log_action("player_1", "头孢", "呼吸科", result="rejected", ddd_used=0.5, rule_violations=["DDD超限"])
        self.logger.log_action("player_1", "万古霉素", "ICU", result="success", ddd_used=2.0)

        stats = self.logger.get_player_stats("player_1")
        assert stats["player_id"] == "player_1"
        assert stats["total_actions"] == 3
        assert stats["total_ddd"] == 3.5
        assert stats["rule_violations_count"] == 1
        assert stats["drugs_used_count"] == 3
        assert stats["departments_visited"] == 2
        assert abs(stats["success_rate"] - 2/3) < 0.01

    def test_export_to_json(self):
        """测试JSON导出"""
        self.logger.log_action("player_1", "青霉素", "ICU", round_number=1)
        self.logger.log_action("player_2", "头孢", "呼吸科", round_number=2)

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            filepath = f.name

        try:
            self.logger.export_to_json(filepath)
            assert Path(filepath).exists()

            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            assert data["total_records"] == 2
            assert len(data["records"]) == 2
        finally:
            Path(filepath).unlink(missing_ok=True)

    def test_export_to_csv(self):
        """测试CSV导出"""
        self.logger.log_action("player_1", "青霉素", "ICU", round_number=1, ddd_used=1.5)
        self.logger.log_action("player_2", "头孢", "呼吸科", round_number=2, ddd_used=0.8)

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            filepath = f.name

        try:
            self.logger.export_to_csv(filepath)
            assert Path(filepath).exists()

            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            assert len(rows) == 2
            assert rows[0]["player_id"] == "player_1"
            assert rows[0]["ddd_used"] == "1.5"
        finally:
            Path(filepath).unlink(missing_ok=True)

    def test_export_to_csv_with_violations(self):
        """测试CSV导出包含违规信息"""
        self.logger.log_action(
            "player_1", "万古霉素", "ICU",
            rule_violations=["DDD超限", "权限不足"]
        )

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            filepath = f.name

        try:
            self.logger.export_to_csv(filepath)
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            assert "DDD超限; 权限不足" in rows[0]["rule_violations"]
        finally:
            Path(filepath).unlink(missing_ok=True)

    def test_load_from_json(self):
        """测试从JSON加载"""
        self.logger.log_action("player_1", "青霉素", "ICU", round_number=1, ddd_used=1.0)

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            filepath = f.name

        try:
            self.logger.export_to_json(filepath)
            new_logger = DecisionLogger()
            new_logger.load_from_json(filepath)
            assert len(new_logger.records) == 1
            assert new_logger.records[0].player_id == "player_1"
            assert new_logger.records[0].drug_name == "青霉素"
        finally:
            Path(filepath).unlink(missing_ok=True)

    def test_clear(self):
        """测试清空日志"""
        self.logger.log_action("player_1", "青霉素", "ICU")
        self.logger.log_action("player_2", "头孢", "呼吸科")
        assert len(self.logger.records) == 2

        self.logger.clear()
        assert len(self.logger.records) == 0

    def test_get_all_records(self):
        """测试获取所有记录"""
        self.logger.log_action("player_1", "青霉素", "ICU")
        self.logger.log_action("player_2", "头孢", "呼吸科")

        records = self.logger.get_all_records()
        assert len(records) == 2

    def test_multiple_players_multiple_rounds(self):
        """测试多玩家多回合场景"""
        for round_num in range(1, 6):
            for player_id in ["p1", "p2", "p3"]:
                self.logger.log_action(
                    player_id=player_id,
                    drug=f"drug_{round_num}",
                    department="ICU",
                    round_number=round_num,
                    ddd_used=round_num * 0.5
                )

        assert len(self.logger.records) == 15

        # 验证玩家统计
        for player_id in ["p1", "p2", "p3"]:
            stats = self.logger.get_player_stats(player_id)
            assert stats["total_actions"] == 5
            assert abs(stats["total_ddd"] - 7.5) < 0.01

        # 验证回合汇总
        for round_num in range(1, 6):
            summary = self.logger.get_round_summary(round_num)
            assert summary["total_actions"] == 3
            assert abs(summary["total_ddd"] - round_num * 1.5) < 0.01