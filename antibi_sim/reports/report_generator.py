"""
综合报表生成器

生成文本摘要和完整报表
"""

from typing import Dict, List, Optional, Any
import json
import os


class ReportGenerator:
    """综合报表生成器"""

    def __init__(self, game_state: Any):
        """初始化报表生成器

        Args:
            game_state: 游戏状态对象
        """
        self.game_state = game_state

    def generate_text_summary(self) -> str:
        """生成文本摘要

        Returns:
            游戏结果文本摘要
        """
        lines = []
        lines.append("=" * 60)
        lines.append("抗菌药耐药危机桌面推演 - 游戏报告")
        lines.append("=" * 60)

        # 游戏基本信息
        lines.append(f"\n游戏轮数: {self.game_state.current_round} / {self.game_state.max_rounds}")
        lines.append(f"游戏状态: {'已结束' if self.game_state.game_over else '进行中'}")
        if self.game_state.winner:
            lines.append(f"获胜者: {self.game_state.winner}")
        else:
            lines.append("游戏结果: 无获胜者（达成最大轮数或失败）")

        # 玩家得分
        lines.append("\n" + "-" * 40)
        lines.append("玩家得分")
        lines.append("-" * 40)

        if self.game_state.players:
            sorted_players = sorted(
                self.game_state.players,
                key=lambda p: p.score,
                reverse=True
            )
            for i, player in enumerate(sorted_players, 1):
                lines.append(f"  {i}. {player.name} ({player.role}): {player.score:.1f} 分")
                lines.append(f"     科室: {player.department}, DDD使用: {player.ddd_used:.1f}")
        else:
            lines.append("  无玩家数据")

        # 科室耐药率
        lines.append("\n" + "-" * 40)
        lines.append("科室耐药率（最终状态）")
        lines.append("-" * 40)

        for dept_id, dept in sorted(self.game_state.departments.items()):
            avg_resist = dept.get_average_resistance()
            lines.append(f"  {dept.name}: 平均耐药率 {avg_resist:.1%}")

            # 各菌株详情
            for strain_id, rate in sorted(dept.current_resistance_matrix.items()):
                strain = self.game_state.strains.get(strain_id)
                strain_name = strain.name if strain else strain_id
                lines.append(f"    - {strain_name}: {rate:.1%}")

        # 历史事件统计
        lines.append("\n" + "-" * 40)
        lines.append("游戏事件统计")
        lines.append("-" * 40)

        total_events = sum(len(r.events) for r in self.game_state.history)
        outbreak_count = sum(1 for r in self.game_state.history if r.outbreak_occurred)
        lines.append(f"  总事件数: {total_events}")
        lines.append(f"  爆发事件: {outbreak_count}")

        # 药物使用统计
        lines.append("\n" + "-" * 40)
        lines.append("药物使用统计")
        lines.append("-" * 40)

        drug_usage: Dict[str, int] = {}
        for round_obj in self.game_state.history:
            for action in round_obj.player_actions:
                drug_id = action.get('drug_id')
                if drug_id:
                    drug_usage[drug_id] = drug_usage.get(drug_id, 0) + 1

        if drug_usage:
            for drug_id, count in sorted(drug_usage.items(), key=lambda x: x[1], reverse=True):
                drug = self.game_state.drugs.get(drug_id)
                drug_name = drug.name if drug else drug_id
                lines.append(f"  {drug_name}: {count} 次")
        else:
            lines.append("  无用药记录")

        lines.append("\n" + "=" * 60)
        lines.append("报告结束")
        lines.append("=" * 60)

        return "\n".join(lines)

    def export_full_report(self, output_dir: str) -> Dict[str, str]:
        """生成综合报表

        Args:
            output_dir: 输出目录

        Returns:
            生成的文件路径字典
        """
        os.makedirs(output_dir, exist_ok=True)
        generated = {}

        # 生成文本摘要
        text_summary = self.generate_text_summary()
        summary_path = os.path.join(output_dir, "game_summary.txt")
        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write(text_summary)
        generated['summary'] = summary_path

        # 生成数据JSON
        data_path = os.path.join(output_dir, "game_data.json")
        game_data = self._serialize_game_state()
        with open(data_path, 'w', encoding='utf-8') as f:
            json.dump(game_data, f, ensure_ascii=False, indent=2)
        generated['data'] = data_path

        # 生成图表
        from .resistance_report import ResistanceChangeReport
        report = ResistanceChangeReport(self.game_state)

        # 耐药率变化趋势图
        line_chart_path = os.path.join(output_dir, "resistance_trend.png")
        if report.generate_line_chart(line_chart_path):
            generated['resistance_trend'] = line_chart_path

        # 科室热力图
        heatmap_path = os.path.join(output_dir, "department_heatmap.png")
        department_matrix = {
            dept_id: dept.current_resistance_matrix
            for dept_id, dept in self.game_state.departments.items()
        }
        if report.generate_heatmap(department_matrix, heatmap_path):
            generated['department_heatmap'] = heatmap_path

        # 玩家得分图
        score_chart_path = os.path.join(output_dir, "player_scores.png")
        if report.generate_player_score_chart(score_chart_path):
            generated['player_scores'] = score_chart_path

        # DDD使用量图
        ddd_chart_path = os.path.join(output_dir, "ddd_usage.png")
        if report.generate_ddd_usage_chart(ddd_chart_path):
            generated['ddd_usage'] = ddd_chart_path

        # 每回合热力图序列
        round_heatmaps = report.generate_resistance_heatmap_by_round(
            os.path.join(output_dir, "rounds")
        )
        if round_heatmaps:
            generated['round_heatmaps'] = round_heatmaps

        return generated

    def _serialize_game_state(self) -> Dict[str, Any]:
        """序列化游戏状态为可JSON化的字典

        Returns:
            游戏状态字典
        """
        def to_primitive(val):
            """将值转换为JSON原始类型"""
            if isinstance(val, (str, int, float, bool, type(None))):
                return val
            elif isinstance(val, (list, tuple)):
                return [to_primitive(v) for v in val]
            elif isinstance(val, dict):
                return {str(k): to_primitive(v) for k, v in val.items()}
            else:
                return str(val)

        return {
            "current_round": int(self.game_state.current_round or 0),
            "max_rounds": int(self.game_state.max_rounds or 10),
            "game_over": bool(self.game_state.game_over or False),
            "winner": str(self.game_state.winner) if self.game_state.winner else None,
            "difficulty": str(self.game_state.difficulty or "normal"),
            "players": [
                {
                    "id": str(getattr(p, 'id', p)),
                    "name": str(getattr(p, 'name', p)),
                    "role": str(getattr(p, 'role', p)),
                    "department": str(getattr(p, 'department', p)),
                    "score": float(getattr(p, 'score', 0) or 0),
                    "ddd_used": float(getattr(p, 'ddd_used', 0) or 0),
                }
                for p in (self.game_state.players or [])
            ],
            "departments": to_primitive(self.game_state.departments or {}),
            "strains": to_primitive(self.game_state.strains or {}),
            "history": [
                {
                    "round_number": int(getattr(r, 'round_number', 0) or 0),
                    "events": list(getattr(r, 'events', []) or []),
                    "outbreak_occurred": bool(getattr(r, 'outbreak_occurred', False) or False),
                    "player_actions": list(getattr(r, 'player_actions', []) or []),
                }
                for r in (self.game_state.history or [])
            ]
        }

    def export_player_usage_csv(self, output_path: str) -> bool:
        """导出玩家用药量为CSV

        Args:
            output_path: 输出文件路径

        Returns:
            是否成功导出
        """
        if not self.game_state.history:
            return False

        lines = ["player_id,drug_id,round,action_type,score_change"]

        for round_obj in self.game_state.history:
            round_num = round_obj.round_number
            for action in round_obj.player_actions:
                player_id = action.get('player_id', '')
                drug_id = action.get('drug_id', '')
                action_type = action.get('action_type', '')
                score_change = action.get('score_change', 0)
                lines.append(f"{player_id},{drug_id},{round_num},{action_type},{score_change}")

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write("\n".join(lines))
            return True
        except Exception:
            return False


def generate_full_report(game_state: Any, output_dir: str) -> Dict[str, str]:
    """便捷函数：生成完整报表

    Args:
        game_state: 游戏状态对象
        output_dir: 输出目录

    Returns:
        生成的文件路径字典
    """
    generator = ReportGenerator(game_state)
    return generator.export_full_report(output_dir)