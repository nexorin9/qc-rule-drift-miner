"""
Excel 导出器
使用 openpyxl 生成 Excel 格式的分析报告
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import (
        Font, PatternFill, Alignment, Border, Side, numbers
    )
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


@dataclass
class ExcelConfig:
    """Excel 报告配置"""
    title: str = "质控规则漂移分析报告"
    author: str = "QC Rule Drift Miner"
    freeze_panes: bool = True


class ExcelExporter:
    """Excel 导出器"""

    # 颜色定义
    HEADER_FILL = PatternFill(start_color="1e40af", end_color="1e40af", fill_type="solid")
    HEADER_FONT = Font(color="ffffff", bold=True)

    PATTERN_HEADER_FILL = PatternFill(start_color="dc2626", end_color="dc2626", fill_type="solid")
    PATTERN_ROW_FILL_1 = PatternFill(start_color="fef2f2", end_color="fef2f2", fill_type="solid")
    PATTERN_ROW_FILL_2 = PatternFill(start_color="ffffff", end_color="ffffff", fill_type="solid")

    RULE_HEADER_FILL = PatternFill(start_color="059669", end_color="059669", fill_type="solid")
    RULE_ROW_FILL_1 = PatternFill(start_color="ecfdf5", end_color="ecfdf5", fill_type="solid")

    RISK_HEADER_FILL = PatternFill(start_color="d97706", end_color="d97706", fill_type="solid")
    RISK_ROW_FILL_1 = PatternFill(start_color="fffbeb", end_color="fffbeb", fill_type="solid")

    OUTLIER_HEADER_FILL = PatternFill(start_color="7c3aed", end_color="7c3aed", fill_type="solid")
    OUTLIER_ROW_FILL_1 = PatternFill(start_color="f5f3ff", end_color="f5f3ff", fill_type="solid")

    STATS_HEADER_FILL = PatternFill(start_color="64748b", end_color="64748b", fill_type="solid")
    STATS_ROW_FILL_1 = PatternFill(start_color="f8fafc", end_color="f8fafc", fill_type="solid")

    BORDER = Border(
        left=Side(style='thin', color='e2e8f0'),
        right=Side(style='thin', color='e2e8f0'),
        top=Side(style='thin', color='e2e8f0'),
        bottom=Side(style='thin', color='e2e8f0')
    )

    def __init__(self, config: Optional[ExcelConfig] = None):
        self.config = config or ExcelConfig()
        self._wb = None

    def export(
        self,
        summary: Dict[str, Any],
        patterns: List[Dict[str, Any]],
        results: Dict[str, Any],
        output_path: str
    ) -> str:
        """生成完整的 Excel 报告"""
        if not OPENPYXL_AVAILABLE:
            raise ImportError(
                "openpyxl is not installed. Please install it with: pip install openpyxl"
            )

        self._wb = openpyxl.Workbook()

        # 删除默认 sheet
        default_sheet = self._wb.active
        self._wb.remove(default_sheet)

        # 创建各个工作表
        self._create_summary_sheet(summary)
        self._create_patterns_sheet(patterns)
        self._create_association_rules_sheet(results.get('association_rules', []))
        self._create_risk_scores_sheet(results.get('risk_scores', {}).get('top_rules', []))
        self._create_outlier_sheet(results.get('outlier_detection', {}))
        self._create_raw_data_sheet(patterns, results)

        # 保存文件
        self._wb.save(output_path)
        return output_path

    def _create_summary_sheet(self, summary: Dict[str, Any]) -> None:
        """创建概览统计工作表"""
        ws = self._wb.create_sheet("概览统计")

        # 标题行
        ws.merge_cells('A1:C1')
        ws['A1'] = self.config.title
        ws['A1'].font = Font(size=16, bold=True, color="1e40af")
        ws['A1'].alignment = Alignment(horizontal='center')

        # 生成时间
        ws['A2'] = f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ws['A2'].font = Font(size=9, color="64748b")

        # 统计表头
        headers = ["指标", "数值", "说明"]
        ws.append([])
        ws.append(headers)
        header_row = ws.max_row
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col)
            cell.fill = self.STATS_HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.alignment = Alignment(horizontal='center')
            cell.border = self.BORDER

        # 统计数据
        stats = [
            ("总修改次数", summary.get('total_modifications', summary.get('total_audit_entries', 0)), "审计日志中的规则修改总次数"),
            ("涉及规则数", summary.get('unique_rules', summary.get('rule_count', 0)), "被修改过的唯一规则数量"),
            ("涉及部门数", summary.get('unique_departments', summary.get('department_count', 0)), "参与规则修改的部门数量"),
            ("关联问题数", summary.get('total_issues_aligned', summary.get('total_issues', 0)), "时间窗口内与规则修改关联的问题数"),
            ("平均关联问题", f"{summary.get('avg_issues_per_mod', 0):.2f}", "每次修改平均关联的问题数"),
        ]

        for idx, (name, value, desc) in enumerate(stats, 1):
            row = ws.max_row + 1
            ws.cell(row=row, column=1, value=name).border = self.BORDER
            ws.cell(row=row, column=2, value=value).border = self.BORDER
            ws.cell(row=row, column=3, value=desc).border = self.BORDER
            fill = self.STATS_ROW_FILL_1 if idx % 2 == 1 else PatternFill()
            for col in range(1, 4):
                ws.cell(row=row, column=col).fill = fill

        # 设置列宽
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 35

        if self.config.freeze_panes:
            ws.freeze_panes = 'A4'

    def _create_patterns_sheet(self, patterns: List[Dict[str, Any]]) -> None:
        """创建反模式工作表"""
        ws = self._wb.create_sheet("反模式检测")

        # 标题
        ws.merge_cells('A1:G1')
        ws['A1'] = "反模式检测结果"
        ws['A1'].font = Font(size=14, bold=True, color="dc2626")
        ws['A1'].alignment = Alignment(horizontal='center')

        # 表头
        headers = ["排名", "规则ID", "类型", "部门", "频次", "关联度", "风险评分"]
        ws.append([])
        ws.append(headers)
        header_row = ws.max_row
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col)
            cell.fill = self.PATTERN_HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.alignment = Alignment(horizontal='center')
            cell.border = self.BORDER

        # 数据行
        for idx, pattern in enumerate(patterns[:50], 1):
            row = ws.max_row + 1
            ws.cell(row=row, column=1, value=idx).border = self.BORDER
            ws.cell(row=row, column=2, value=pattern.get('rule_id', 'unknown')).border = self.BORDER
            ws.cell(row=row, column=3, value=pattern.get('pattern_type', '').replace('_', ' ')).border = self.BORDER
            ws.cell(row=row, column=4, value=pattern.get('department', '未知')).border = self.BORDER
            ws.cell(row=row, column=5, value=pattern.get('frequency', 0)).border = self.BORDER
            ws.cell(row=row, column=6, value=round(pattern.get('issue_correlation', 0), 4)).border = self.BORDER
            ws.cell(row=row, column=7, value=round(pattern.get('severity_score', 0), 4)).border = self.BORDER

            fill = self.PATTERN_ROW_FILL_1 if idx % 2 == 1 else self.PATTERN_ROW_FILL_2
            for col in range(1, 8):
                ws.cell(row=row, column=col).fill = fill

        # 设置列宽
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 22
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 10
        ws.column_dimensions['F'].width = 12
        ws.column_dimensions['G'].width = 12

        if self.config.freeze_panes:
            ws.freeze_panes = 'A4'

    def _create_association_rules_sheet(self, rules: List[Dict[str, Any]]) -> None:
        """创建关联规则工作表"""
        ws = self._wb.create_sheet("关联规则")

        # 标题
        ws.merge_cells('A1:F1')
        ws['A1'] = "Apriori 关联规则"
        ws['A1'].font = Font(size=14, bold=True, color="059669")
        ws['A1'].alignment = Alignment(horizontal='center')

        # 表头
        headers = ["#", "前项 (Antecedent)", "后项 (Consequent)", "支持度", "置信度", "提升度"]
        ws.append([])
        ws.append(headers)
        header_row = ws.max_row
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col)
            cell.fill = self.RULE_HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.alignment = Alignment(horizontal='center')
            cell.border = self.BORDER

        # 数据行
        for idx, rule in enumerate(rules[:50], 1):
            row = ws.max_row + 1
            antecedent = ', '.join(rule.get('antecedent', [])[:3])
            consequent = ', '.join(rule.get('consequent', [])[:3])

            ws.cell(row=row, column=1, value=idx).border = self.BORDER
            ws.cell(row=row, column=2, value=antecedent).border = self.BORDER
            ws.cell(row=row, column=3, value=consequent).border = self.BORDER
            ws.cell(row=row, column=4, value=round(rule.get('support', 0), 4)).border = self.BORDER
            ws.cell(row=row, column=5, value=round(rule.get('confidence', 0), 4)).border = self.BORDER
            ws.cell(row=row, column=6, value=round(rule.get('lift', 1.0), 4)).border = self.BORDER

            fill = self.RULE_ROW_FILL_1 if idx % 2 == 1 else PatternFill()
            for col in range(1, 7):
                ws.cell(row=row, column=col).fill = fill

        # 设置列宽
        ws.column_dimensions['A'].width = 6
        ws.column_dimensions['B'].width = 30
        ws.column_dimensions['C'].width = 30
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 12
        ws.column_dimensions['F'].width = 12

        if self.config.freeze_panes:
            ws.freeze_panes = 'A4'

    def _create_risk_scores_sheet(self, risk_rules: List[Dict[str, Any]]) -> None:
        """创建风险评分工作表"""
        ws = self._wb.create_sheet("风险评分")

        # 标题
        ws.merge_cells('A1:G1')
        ws['A1'] = "高风险规则评分"
        ws['A1'].font = Font(size=14, bold=True, color="d97706")
        ws['A1'].alignment = Alignment(horizontal='center')

        # 表头
        headers = ["规则ID", "部门", "修改频次", "问题关联", "严重度和", "风险评分", "证据摘要"]
        ws.append([])
        ws.append(headers)
        header_row = ws.max_row
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col)
            cell.fill = self.RISK_HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.alignment = Alignment(horizontal='center')
            cell.border = self.BORDER

        # 数据行
        for idx, rule in enumerate(risk_rules[:50], 1):
            row = ws.max_row + 1
            ws.cell(row=row, column=1, value=rule.get('rule_id', 'unknown')).border = self.BORDER
            ws.cell(row=row, column=2, value=rule.get('department', '未知')).border = self.BORDER
            ws.cell(row=row, column=3, value=rule.get('modify_freq', 0)).border = self.BORDER
            ws.cell(row=row, column=4, value=round(rule.get('issue_correlation', 0), 4)).border = self.BORDER
            ws.cell(row=row, column=5, value=round(rule.get('severity_sum', 0), 2)).border = self.BORDER
            ws.cell(row=row, column=6, value=round(rule.get('risk_score', 0), 4)).border = self.BORDER
            ws.cell(row=row, column=7, value=str(rule.get('evidence', ''))[:50]).border = self.BORDER

            fill = self.RISK_ROW_FILL_1 if idx % 2 == 1 else PatternFill()
            for col in range(1, 8):
                ws.cell(row=row, column=col).fill = fill

        # 设置列宽
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 12
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 12
        ws.column_dimensions['F'].width = 12
        ws.column_dimensions['G'].width = 30

        if self.config.freeze_panes:
            ws.freeze_panes = 'A4'

    def _create_outlier_sheet(self, outlier_data: Dict[str, Any]) -> None:
        """创建离群规则工作表"""
        ws = self._wb.create_sheet("离群规则")

        # 标题
        ws.merge_cells('A1:D1')
        ws['A1'] = "离群规则检测"
        ws['A1'].font = Font(size=14, bold=True, color="7c3aed")
        ws['A1'].alignment = Alignment(horizontal='center')

        # 统计信息
        stats = outlier_data.get('statistics', {})
        ws.append([])
        ws.append(["指标", "数值"])
        header_row = ws.max_row
        for col in range(1, 3):
            cell = ws.cell(row=header_row, column=col)
            cell.fill = self.OUTLIER_HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.alignment = Alignment(horizontal='center')
            cell.border = self.BORDER

        stat_items = [
            ("离群规则数", stats.get('outlier_count', 0)),
            ("Z-score 阈值", stats.get('zscore_threshold', 2.0)),
            ("IQR 乘数", stats.get('iqr_multiplier', 1.5)),
            ("规则总数", stats.get('total_rules', 0)),
        ]

        for idx, (name, value) in enumerate(stat_items, 1):
            row = ws.max_row + 1
            ws.cell(row=row, column=1, value=name).border = self.BORDER
            ws.cell(row=row, column=2, value=value).border = self.BORDER
            fill = self.OUTLIER_ROW_FILL_1 if idx % 2 == 1 else PatternFill()
            for col in range(1, 3):
                ws.cell(row=row, column=col).fill = fill

        # 离群规则列表
        ws.append([])
        ws.append(["规则ID", "部门", "检测方法", "异常程度"])
        header_row = ws.max_row
        for col in range(1, 5):
            cell = ws.cell(row=header_row, column=col)
            cell.fill = self.OUTLIER_HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.alignment = Alignment(horizontal='center')
            cell.border = self.BORDER

        outlier_rules = outlier_data.get('outlier_rules', [])
        for idx, rule in enumerate(outlier_rules[:50], 1):
            row = ws.max_row + 1
            ws.cell(row=row, column=1, value=rule.get('rule_id', 'unknown')).border = self.BORDER
            ws.cell(row=row, column=2, value=rule.get('department', '未知')).border = self.BORDER
            ws.cell(row=row, column=3, value=rule.get('detection_method', 'N/A')).border = self.BORDER
            ws.cell(row=row, column=4, value=round(rule.get('anomaly_score', 0), 4)).border = self.BORDER

            fill = self.OUTLIER_ROW_FILL_1 if idx % 2 == 1 else PatternFill()
            for col in range(1, 5):
                ws.cell(row=row, column=col).fill = fill

        # 设置列宽
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 12

        if self.config.freeze_panes:
            ws.freeze_panes = 'A4'

    def _create_raw_data_sheet(self, patterns: List[Dict[str, Any]], results: Dict[str, Any]) -> None:
        """创建原始数据工作表"""
        ws = self._wb.create_sheet("原始数据")

        # 标题
        ws.merge_cells('A1:E1')
        ws['A1'] = "原始 JSON 数据摘要"
        ws['A1'].font = Font(size=14, bold=True, color="475569")
        ws['A1'].alignment = Alignment(horizontal='center')

        # 元数据
        metadata = results.get('metadata', {})
        ws.append([])
        ws.append(["元数据字段", "值"])
        header_row = ws.max_row
        for col in range(1, 3):
            cell = ws.cell(row=header_row, column=col)
            cell.fill = self.STATS_HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.border = self.BORDER

        meta_items = [
            ("审计日志路径", metadata.get('audit_log_path', 'N/A')),
            ("问题记录路径", metadata.get('issues_path', 'N/A')),
            ("时间窗口(天)", metadata.get('window_days', 'N/A')),
            ("最小支持度", metadata.get('min_support', 'N/A')),
            ("最小置信度", metadata.get('min_confidence', 'N/A')),
        ]

        for idx, (name, value) in enumerate(meta_items, 1):
            row = ws.max_row + 1
            ws.cell(row=row, column=1, value=name).border = self.BORDER
            ws.cell(row=row, column=2, value=str(value)).border = self.BORDER
            fill = self.STATS_ROW_FILL_1 if idx % 2 == 1 else PatternFill()
            for col in range(1, 3):
                ws.cell(row=row, column=col).fill = fill

        # 变更类型分布
        ws.append([])
        ws.append(["变更类型分布", "次数"])
        header_row = ws.max_row
        for col in range(1, 3):
            cell = ws.cell(row=header_row, column=col)
            cell.fill = self.PATTERN_HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.border = self.BORDER

        change_dist = results.get('rule_changes', {}).get('change_type_distribution', {})
        if isinstance(change_dist, dict):
            for idx, (change_type, count) in enumerate(change_dist.items(), 1):
                row = ws.max_row + 1
                ws.cell(row=row, column=1, value=change_type).border = self.BORDER
                ws.cell(row=row, column=2, value=count).border = self.BORDER
                fill = self.PATTERN_ROW_FILL_1 if idx % 2 == 1 else PatternFill()
                for col in range(1, 3):
                    ws.cell(row=row, column=col).fill = fill

        # 设置列宽
        ws.column_dimensions['A'].width = 25
        ws.column_dimensions['B'].width = 40

        if self.config.freeze_panes:
            ws.freeze_panes = 'A4'

    def get_available(self) -> bool:
        """检查 openpyxl 是否可用"""
        return OPENPYXL_AVAILABLE