"""
PDF 导出器
使用 reportlab 生成 PDF 格式的分析报告
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, Image, KeepTogether
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


@dataclass
class PDFConfig:
    """PDF 报告配置"""
    title: str = "质控规则漂移分析报告"
    author: str = "QC Rule Drift Miner"
    page_size: str = "A4"
    title_font_size: int = 24
    heading_font_size: int = 16
    body_font_size: int = 10


class PDFExporter:
    """PDF 导出器"""

    def __init__(self, config: Optional[PDFConfig] = None):
        self.config = config or PDFConfig()
        self._styles = None

    def _get_styles(self):
        """获取样式表"""
        if self._styles is None:
            self._styles = getSampleStyleSheet()

            # 自定义样式
            self._styles.add(ParagraphStyle(
                name='CustomTitle',
                parent=self._styles['Heading1'],
                fontSize=self.config.title_font_size,
                alignment=TA_CENTER,
                spaceAfter=30,
                textColor=colors.HexColor('#1e40af')
            ))

            self._styles.add(ParagraphStyle(
                name='CustomHeading',
                parent=self._styles['Heading2'],
                fontSize=self.config.heading_font_size,
                spaceBefore=20,
                spaceAfter=10,
                textColor=colors.HexColor('#1e40af')
            ))

            self._styles.add(ParagraphStyle(
                name='CustomBody',
                parent=self._styles['Normal'],
                fontSize=self.config.body_font_size,
                spaceAfter=6
            ))

            self._styles.add(ParagraphStyle(
                name='SmallText',
                parent=self._styles['Normal'],
                fontSize=8,
                textColor=colors.gray
            ))

        return self._styles

    def export(
        self,
        summary: Dict[str, Any],
        patterns: List[Dict[str, Any]],
        results: Dict[str, Any],
        output_path: str
    ) -> str:
        """生成完整的 PDF 报告"""
        if not REPORTLAB_AVAILABLE:
            raise ImportError(
                "reportlab is not installed. Please install it with: pip install reportlab"
            )

        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4 if self.config.page_size == "A4" else letter,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )

        story = []

        # 标题
        styles = self._get_styles()
        story.append(Paragraph(self.config.title, styles['CustomTitle']))
        story.append(Spacer(1, 0.3*inch))

        # 生成日期
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        story.append(Paragraph(
            f"<i>生成时间: {date_str}</i>",
            styles['SmallText']
        ))
        story.append(Spacer(1, 0.5*inch))

        # 概览统计
        story.extend(self._build_overview_section(summary, styles))

        # 反模式检测结果
        story.extend(self._build_patterns_section(patterns, styles))

        # 关联规则
        story.extend(self._build_association_rules_section(results, styles))

        # 风险评分
        story.extend(self._build_risk_scores_section(results, styles))

        # 离群规则检测
        story.extend(self._build_outlier_section(results, styles))

        # 页脚
        story.append(Spacer(1, 0.5*inch))
        story.append(Paragraph(
            "质控规则漂移挖掘机 · QC Rule Drift Miner",
            styles['SmallText']
        ))

        doc.build(story)
        return output_path

    def _build_overview_section(self, summary: Dict[str, Any], styles) -> List:
        """构建概览统计章节"""
        elements = []

        elements.append(Paragraph("概览统计", styles['CustomHeading']))

        stats_data = [
            ["指标", "数值"],
            ["总修改次数", str(summary.get('total_modifications', summary.get('total_audit_entries', 0)))],
            ["涉及规则数", str(summary.get('unique_rules', summary.get('rule_count', 0)))],
            ["涉及部门数", str(summary.get('unique_departments', summary.get('department_count', 0)))],
            ["关联问题数", str(summary.get('total_issues_aligned', summary.get('total_issues', 0)))],
            ["平均关联问题", f"{summary.get('avg_issues_per_mod', 0):.2f}"],
        ]

        table = Table(stats_data, colWidths=[4*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f1f5f9')),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.3*inch))

        return elements

    def _build_patterns_section(self, patterns: List[Dict[str, Any]], styles) -> List:
        """构建反模式章节"""
        elements = []
        elements.append(Paragraph("反模式检测结果", styles['CustomHeading']))

        if not patterns:
            elements.append(Paragraph("未检测到反模式", styles['CustomBody']))
            return elements

        # 表头
        patterns_data = [
            ["排名", "规则ID", "类型", "频次", "关联度", "风险评分"]
        ]

        for idx, pattern in enumerate(patterns[:15], 1):
            patterns_data.append([
                str(idx),
                str(pattern.get('rule_id', 'unknown'))[:12],
                pattern.get('pattern_type', '').replace('_', ' ')[:15],
                str(pattern.get('frequency', 0)),
                f"{pattern.get('issue_correlation', 0):.2f}",
                f"{pattern.get('severity_score', 0):.2f}"
            ])

        table = Table(patterns_data, colWidths=[0.6*inch, 1.2*inch, 1.5*inch, 0.8*inch, 0.8*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dc2626')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#fef2f2')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#fecaca')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#fef2f2'), colors.white]),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.3*inch))

        return elements

    def _build_association_rules_section(self, results: Dict[str, Any], styles) -> List:
        """构建关联规则章节"""
        elements = []
        elements.append(Paragraph("关联规则 (Top 10)", styles['CustomHeading']))

        rules = results.get('association_rules', [])
        if not rules:
            elements.append(Paragraph("未发现关联规则", styles['CustomBody']))
            return elements

        rules_data = [
            ["#", "前项", "后项", "支持度", "置信度", "提升度"]
        ]

        for idx, rule in enumerate(rules[:10], 1):
            antecedent = ', '.join(rule.get('antecedent', [])[:2])
            consequent = ', '.join(rule.get('consequent', [])[:2])
            rules_data.append([
                str(idx),
                antecedent[:20],
                consequent[:20],
                f"{rule.get('support', 0):.4f}",
                f"{rule.get('confidence', 0):.4f}",
                f"{rule.get('lift', 1.0):.4f}"
            ])

        table = Table(rules_data, colWidths=[0.4*inch, 2*inch, 2*inch, 0.8*inch, 0.8*inch, 0.7*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#059669')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ecfdf5')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#a7f3d0')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 7),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.3*inch))

        return elements

    def _build_risk_scores_section(self, results: Dict[str, Any], styles) -> List:
        """构建风险评分章节"""
        elements = []
        elements.append(Paragraph("高风险规则 (Top 10)", styles['CustomHeading']))

        risk_scores = results.get('risk_scores', {}).get('top_rules', [])
        if not risk_scores:
            elements.append(Paragraph("无风险评分数据", styles['CustomBody']))
            return elements

        risk_data = [
            ["规则ID", "部门", "修改频次", "问题关联", "风险评分"]
        ]

        for rule in risk_scores[:10]:
            risk_data.append([
                str(rule.get('rule_id', 'unknown'))[:12],
                str(rule.get('department', '未知'))[:8],
                str(rule.get('modify_freq', 0)),
                f"{rule.get('issue_correlation', 0):.2f}",
                f"{rule.get('risk_score', 0):.4f}"
            ])

        table = Table(risk_data, colWidths=[1.5*inch, 1*inch, 1*inch, 1*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d97706')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#fffbeb')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#fcd34d')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.3*inch))

        return elements

    def _build_outlier_section(self, results: Dict[str, Any], styles) -> List:
        """构建离群规则章节"""
        elements = []
        elements.append(Paragraph("离群规则检测", styles['CustomHeading']))

        outlier_data = results.get('outlier_detection', {})
        stats = outlier_data.get('statistics', {})

        if not stats:
            elements.append(Paragraph("无离群规则数据", styles['CustomBody']))
            return elements

        outlier_stats = [
            ["指标", "数值"],
            ["离群规则数", str(stats.get('outlier_count', 0))],
            ["Z-score 阈值", str(stats.get('zscore_threshold', 2.0))],
            ["IQR 乘数", str(stats.get('iqr_multiplier', 1.5))],
        ]

        table = Table(outlier_stats, colWidths=[3*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7c3aed')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f5f3ff')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#c4b5fd')),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.3*inch))

        return elements

    def get_available(self) -> bool:
        """检查 reportlab 是否可用"""
        return REPORTLAB_AVAILABLE