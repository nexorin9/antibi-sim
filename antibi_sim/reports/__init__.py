"""
结果导出与报表生成模块

游戏结束后输出可视化结果：耐药率变化图、用药习惯分析
"""

from .resistance_report import ResistanceChangeReport
from .report_generator import ReportGenerator, generate_full_report

__all__ = ["ResistanceChangeReport", "ReportGenerator", "generate_full_report"]