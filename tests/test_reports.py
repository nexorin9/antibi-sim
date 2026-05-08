"""
报表生成模块测试
"""

import pytest
import os
import tempfile
import shutil
from unittest.mock import MagicMock, Mock

from antibi_sim.reports import ResistanceChangeReport, ReportGenerator, generate_full_report


@pytest.fixture
def mock_game_state():
    """创建模拟游戏状态"""
    state = MagicMock()

    # 模拟菌株
    mock_strain = MagicMock()
    mock_strain.id = "MRSA"
    mock_strain.name = "耐甲氧西林金黄色葡萄球菌"
    mock_strain.strain_type = "MRSA"
    state.strains = {"MRSA": mock_strain}

    # 模拟科室
    mock_dept = MagicMock()
    mock_dept.id = "ICU"
    mock_dept.name = "重症监护室"
    mock_dept.current_resistance_matrix = {"MRSA": 0.3}
    mock_dept.get_average_resistance.return_value = 0.3
    state.departments = {"ICU": mock_dept}

    # 模拟玩家
    mock_player = MagicMock()
    mock_player.id = "player1"
    mock_player.name = "张三"
    mock_player.role = "临床药师"
    mock_player.department = "ICU"
    mock_player.score = 85.0
    mock_player.ddd_used = 35.0
    state.players = [mock_player]

    # 模拟回合历史
    mock_round = MagicMock()
    mock_round.round_number = 1
    mock_round.events = ["患者入院"]
    mock_round.outbreak_occurred = False
    mock_round.player_actions = [
        {"player_id": "player1", "drug_id": "drug1", "action_type": "prescribe", "score_change": 10}
    ]
    state.history = [mock_round]

    state.current_round = 1
    state.max_rounds = 10
    state.game_over = False
    state.winner = None
    state.difficulty = "normal"

    return state


@pytest.fixture
def temp_output_dir():
    """创建临时输出目录"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


class TestResistanceChangeReport:
    """耐药率变化报表测试"""

    def test_init(self, mock_game_state):
        """测试初始化"""
        report = ResistanceChangeReport(mock_game_state)
        assert report.game_state is mock_game_state

    def test_generate_line_chart_no_history(self, mock_game_state, temp_output_dir):
        """测试无历史数据时生成折线图失败"""
        mock_game_state.history = []
        report = ResistanceChangeReport(mock_game_state)

        output_path = os.path.join(temp_output_dir, "no_history_test.png")
        result = report.generate_line_chart(output_path)
        assert result is False
        # 不需要手动删除，temp_output_dir fixture会自动清理

    def test_generate_line_chart_success(self, mock_game_state, temp_output_dir):
        """测试成功生成折线图"""
        report = ResistanceChangeReport(mock_game_state)
        output_path = os.path.join(temp_output_dir, "line_chart.png")

        result = report.generate_line_chart(output_path)
        assert result is True
        assert os.path.exists(output_path)

    def test_generate_bar_chart_empty_data(self, mock_game_state, temp_output_dir):
        """测试空数据生成柱状图失败"""
        report = ResistanceChangeReport(mock_game_state)
        output_path = os.path.join(temp_output_dir, "bar_chart.png")

        result = report.generate_bar_chart({}, output_path)
        assert result is False

    def test_generate_bar_chart_success(self, mock_game_state, temp_output_dir):
        """测试成功生成柱状图"""
        report = ResistanceChangeReport(mock_game_state)
        output_path = os.path.join(temp_output_dir, "bar_chart.png")

        player_usage = {
            "player1": {"drug1": 5, "drug2": 3},
            "player2": {"drug1": 2, "drug2": 4}
        }

        result = report.generate_bar_chart(player_usage, output_path)
        assert result is True
        assert os.path.exists(output_path)

    def test_generate_heatmap_empty_data(self, mock_game_state, temp_output_dir):
        """测试空数据生成热力图失败"""
        report = ResistanceChangeReport(mock_game_state)
        output_path = os.path.join(temp_output_dir, "heatmap.png")

        result = report.generate_heatmap({}, output_path)
        assert result is False

    def test_generate_heatmap_success(self, mock_game_state, temp_output_dir):
        """测试成功生成热力图"""
        report = ResistanceChangeReport(mock_game_state)
        output_path = os.path.join(temp_output_dir, "heatmap.png")

        department_matrix = {
            "ICU": {"MRSA": 0.3, "ESBL": 0.5},
            "呼吸科": {"MRSA": 0.4, "ESBL": 0.6}
        }

        result = report.generate_heatmap(department_matrix, output_path)
        assert result is True
        assert os.path.exists(output_path)

    def test_generate_resistance_heatmap_by_round(self, mock_game_state, temp_output_dir):
        """测试生成每回合热力图"""
        report = ResistanceChangeReport(mock_game_state)
        output_dir = os.path.join(temp_output_dir, "rounds")

        files = report.generate_resistance_heatmap_by_round(output_dir)
        # 至少有1个回合
        assert len(files) >= 1

    def test_generate_player_score_chart(self, mock_game_state, temp_output_dir):
        """测试生成玩家得分图"""
        report = ResistanceChangeReport(mock_game_state)
        output_path = os.path.join(temp_output_dir, "scores.png")

        result = report.generate_player_score_chart(output_path)
        assert result is True
        assert os.path.exists(output_path)

    def test_generate_ddd_usage_chart(self, mock_game_state, temp_output_dir):
        """测试生成DDD使用量图"""
        report = ResistanceChangeReport(mock_game_state)
        output_path = os.path.join(temp_output_dir, "ddd.png")

        result = report.generate_ddd_usage_chart(output_path)
        assert result is True
        assert os.path.exists(output_path)


class TestReportGenerator:
    """综合报表生成器测试"""

    def test_init(self, mock_game_state):
        """测试初始化"""
        generator = ReportGenerator(mock_game_state)
        assert generator.game_state is mock_game_state

    def test_generate_text_summary(self, mock_game_state):
        """测试生成文本摘要"""
        generator = ReportGenerator(mock_game_state)
        summary = generator.generate_text_summary()

        assert "抗菌药耐药危机桌面推演" in summary
        assert "游戏轮数" in summary
        assert "玩家得分" in summary
        assert "科室耐药率" in summary

    def test_export_player_usage_csv_no_history(self, mock_game_state, temp_output_dir):
        """测试无历史时导出CSV失败"""
        mock_game_state.history = []
        generator = ReportGenerator(mock_game_state)
        output_path = os.path.join(temp_output_dir, "usage.csv")

        result = generator.export_player_usage_csv(output_path)
        assert result is False

    def test_export_player_usage_csv_success(self, mock_game_state, temp_output_dir):
        """测试成功导出CSV"""
        generator = ReportGenerator(mock_game_state)
        output_path = os.path.join(temp_output_dir, "usage.csv")

        result = generator.export_player_usage_csv(output_path)
        assert result is True
        assert os.path.exists(output_path)

    def test_export_full_report(self, mock_game_state, temp_output_dir):
        """测试生成完整报表"""
        generator = ReportGenerator(mock_game_state)
        files = generator.export_full_report(temp_output_dir)

        assert 'summary' in files
        assert 'data' in files
        assert os.path.exists(files['summary'])
        assert os.path.exists(files['data'])

    def test_generate_full_report_function(self, mock_game_state, temp_output_dir):
        """测试便捷函数"""
        files = generate_full_report(mock_game_state, temp_output_dir)

        assert 'summary' in files
        assert 'data' in files