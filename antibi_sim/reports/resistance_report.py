"""
耐药率变化报表生成

生成耐药率变化折线图、用药量柱状图、科室耐药率热力图等
"""

import matplotlib
matplotlib.use('Agg')  # 非交互式后端
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import os


class ResistanceChangeReport:
    """耐药率变化报表生成器"""

    def __init__(self, game_state: Any):
        """初始化报表生成器

        Args:
            game_state: 游戏状态对象
        """
        self.game_state = game_state
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False

    def generate_line_chart(
        self,
        output_path: str,
        title: str = "耐药率变化趋势"
    ) -> bool:
        """生成耐药率变化折线图

        Args:
            output_path: 输出文件路径
            title: 图表标题

        Returns:
            是否成功生成
        """
        if not self.game_state.history:
            return False

        # 收集所有菌株和科室的数据
        strain_ids = list(self.game_state.strains.keys())
        department_ids = list(self.game_state.departments.keys())

        # 设置图表
        fig, ax = plt.subplots(figsize=(12, 6))

        # 为每种菌株绘制一条线（按科室聚合平均）
        colors = list(mcolors.TABLEAU_COLORS.values())
        line_styles = ['-', '--', '-.', ':']

        for i, strain_id in enumerate(strain_ids):
            rounds = []
            rates = []

            for round_obj in self.game_state.history:
                round_num = round_obj.round_number
                # 计算所有科室该菌株的平均耐药率
                total_rate = 0.0
                count = 0
                for dept in self.game_state.departments.values():
                    if strain_id in dept.current_resistance_matrix:
                        total_rate += dept.current_resistance_matrix[strain_id]
                        count += 1

                if count > 0:
                    rounds.append(round_num)
                    rates.append(total_rate / count)

            if rounds:
                ax.plot(
                    rounds, rates,
                    label=strain_id,
                    color=colors[i % len(colors)],
                    linestyle=line_styles[i % len(line_styles)],
                    linewidth=2,
                    marker='o',
                    markersize=4
                )

        ax.set_xlabel('回合', fontsize=12)
        ax.set_ylabel('平均耐药率', fontsize=12)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', fontsize=10)
        ax.grid(True, alpha=0.3)
        ax.set_ylim(0, 1.0)

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

        return os.path.exists(output_path)

    def generate_bar_chart(
        self,
        player_usage: Dict[str, Dict[str, float]],
        output_path: str,
        title: str = "玩家用药量统计"
    ) -> bool:
        """生成玩家用药量柱状图

        Args:
            player_usage: 玩家用药量数据 {player_id: {drug_id: count}}
            output_path: 输出文件路径
            title: 图表标题

        Returns:
            是否成功生成
        """
        if not player_usage:
            return False

        players = list(player_usage.keys())
        drug_ids = set()
        for usage in player_usage.values():
            drug_ids.update(usage.keys())
        drug_ids = sorted(drug_ids)

        if not drug_ids:
            return False

        # 准备数据
        data = np.zeros((len(players), len(drug_ids)))
        for i, player_id in enumerate(players):
            for j, drug_id in enumerate(drug_ids):
                data[i][j] = player_usage[player_id].get(drug_id, 0)

        # 设置图表
        fig, ax = plt.subplots(figsize=(14, 6))

        x = np.arange(len(players))
        width = 0.8 / len(drug_ids)

        for j, drug_id in enumerate(drug_ids):
            offsets = x + (j - len(drug_ids) / 2 + 0.5) * width
            bars = ax.bar(offsets, data[:, j], width, label=drug_id)

        ax.set_xlabel('玩家', fontsize=12)
        ax.set_ylabel('用药量', fontsize=12)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(players, rotation=45, ha='right')
        ax.legend(title='药物', loc='upper right', fontsize=9)
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

        return os.path.exists(output_path)

    def generate_heatmap(
        self,
        department_matrix: Dict[str, Dict[str, float]],
        output_path: str,
        title: str = "科室耐药率热力图"
    ) -> bool:
        """生成科室耐药率热力图

        Args:
            department_matrix: 科室耐药矩阵 {department_id: {strain_id: rate}}
            output_path: 输出文件路径
            title: 图表标题

        Returns:
            是否成功生成
        """
        if not department_matrix:
            return False

        departments = sorted(department_matrix.keys())
        strain_ids = set()
        for matrix in department_matrix.values():
            strain_ids.update(matrix.keys())
        strain_ids = sorted(strain_ids)

        if not departments or not strain_ids:
            return False

        # 构建热力图数据
        data = np.zeros((len(departments), len(strain_ids)))
        for i, dept_id in enumerate(departments):
            for j, strain_id in enumerate(strain_ids):
                data[i][j] = department_matrix[dept_id].get(strain_id, 0.0)

        # 设置图表
        fig, ax = plt.subplots(figsize=(10, 8))

        im = ax.imshow(data, cmap='YlOrRd', aspect='auto', vmin=0, vmax=1)

        # 设置坐标轴
        ax.set_xticks(np.arange(len(strain_ids)))
        ax.set_yticks(np.arange(len(departments)))
        ax.set_xticklabels(strain_ids, rotation=45, ha='right')
        ax.set_yticklabels(departments)

        # 添加数值标签
        for i in range(len(departments)):
            for j in range(len(strain_ids)):
                text = ax.text(j, i, f'{data[i, j]:.2f}',
                               ha='center', va='center', color='black', fontsize=9)

        ax.set_title(title, fontsize=14, fontweight='bold')
        fig.colorbar(im, ax=ax, label='耐药率')

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

        return os.path.exists(output_path)

    def generate_resistance_heatmap_by_round(
        self,
        output_dir: str,
        prefix: str = "round"
    ) -> List[str]:
        """生成每回合的耐药率热力图

        Args:
            output_dir: 输出目录
            prefix: 文件名前缀

        Returns:
            生成的文件路径列表
        """
        os.makedirs(output_dir, exist_ok=True)
        generated_files = []

        for round_obj in self.game_state.history:
            round_num = round_obj.round_number

            # 构建该回合的科室-菌株矩阵
            department_matrix = {}
            for dept_id, dept in self.game_state.departments.items():
                department_matrix[dept_id] = dept.current_resistance_matrix.copy()

            output_path = os.path.join(output_dir, f"{prefix}_r{round_num:02d}_heatmap.png")
            if self.generate_heatmap(department_matrix, output_path,
                                    title=f"第{round_num}回合 科室耐药率"):
                generated_files.append(output_path)

        return generated_files

    def generate_player_score_chart(
        self,
        output_path: str,
        title: str = "玩家得分变化"
    ) -> bool:
        """生成玩家得分变化图

        Args:
            output_path: 输出文件路径
            title: 图表标题

        Returns:
            是否成功生成
        """
        if not self.game_state.history:
            return False

        players = [p.id for p in self.game_state.players]
        if not players:
            return False

        # 计算每回合玩家得分
        rounds = [r.round_number for r in self.game_state.history]

        fig, ax = plt.subplots(figsize=(12, 6))

        colors = list(mcolors.TABLEAU_COLORS.values())

        for i, player_id in enumerate(players):
            scores = []
            for round_obj in self.game_state.history:
                # 从player_actions中获取该玩家该回合的得分
                score = 0.0
                for action in round_obj.player_actions:
                    if action.get('player_id') == player_id:
                        score += action.get('score_change', 0)
                scores.append(score)

            if scores:
                ax.plot(rounds, scores, label=player_id,
                        color=colors[i % len(colors)],
                        linewidth=2, marker='s', markersize=4)

        ax.set_xlabel('回合', fontsize=12)
        ax.set_ylabel('得分', fontsize=12)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', fontsize=10)
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

        return os.path.exists(output_path)

    def generate_ddd_usage_chart(
        self,
        output_path: str,
        title: str = "DDD使用量统计"
    ) -> bool:
        """生成DDD使用量柱状图

        Args:
            output_path: 输出文件路径
            title: 图表标题

        Returns:
            是否成功生成
        """
        if not self.game_state.players:
            return False

        players = [p.id for p in self.game_state.players]
        ddd_values = [p.ddd_used for p in self.game_state.players]

        fig, ax = plt.subplots(figsize=(10, 6))

        bars = ax.bar(players, ddd_values, color='steelblue', edgecolor='black')

        # 添加数值标签
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height:.1f}',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=10)

        ax.set_xlabel('玩家', fontsize=12)
        ax.set_ylabel('DDD/千人', fontsize=12)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')

        # 添加DDD阈值参考线（假设阈值为50）
        threshold = 50
        ax.axhline(y=threshold, color='red', linestyle='--', linewidth=1.5,
                   label=f'DDD阈值 ({threshold})')
        ax.legend()

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()

        return os.path.exists(output_path)