"""
CLI 彩色报告生成器
使用 ANSI color codes 输出彩色报告
支持中英文双语
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import json

from .i18n import I18n, get_translation, t

# ANSI 颜色码
class Colors:
    """ANSI 颜色常量"""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    # 前景色
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # 亮色
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"


@dataclass
class ReportSection:
    """报告章节"""
    title: str
    content: str
    color: str = Colors.WHITE
    is_bold: bool = False


class CLIReporter:
    """CLI 彩色报告生成器"""

    def __init__(self, use_color: bool = True, lang: str = 'zh'):
        self.use_color = use_color
        self._sections: List[ReportSection] = []
        self._i18n = I18n(lang)

    def set_language(self, lang: str) -> None:
        """设置语言"""
        self._i18n.set_language(lang)

    def _tr(self, key: str) -> str:
        """获取翻译"""
        return self._i18n.tr(key)

    def _colorize(self, text: str, color: str) -> str:
        """应用颜色"""
        if not self.use_color:
            return text
        return f"{color}{text}{Colors.RESET}"

    def _bold(self, text: str) -> str:
        """加粗"""
        if not self.use_color:
            return text
        return f"{Colors.BOLD}{text}{Colors.RESET}"

    def print_header(self, title: str = None) -> None:
        """打印报告标题"""
        if title is None:
            title = self._tr('report_title')
        border = "=" * 60
        print()
        print(self._colorize(border, Colors.CYAN))
        print(self._colorize(self._bold(f"  {title}"), Colors.CYAN))
        print(self._colorize(border, Colors.CYAN))
        print()

    def print_summary(self, stats: Dict[str, Any]) -> None:
        """打印概览统计"""
        print(self._colorize(self._bold(self._tr('overview')), Colors.YELLOW))
        print()

        avg_issues = stats.get('avg_issues_per_mod', 0)

        # 动态获取翻译标签
        total_mod_label = self._tr('total_modifications')
        unique_rules_label = self._tr('unique_rules')
        unique_depts_label = self._tr('unique_departments')
        total_issues_label = self._tr('total_issues_aligned')
        avg_issues_label = self._tr('avg_issues_per_mod')

        stats_lines = [
            f"  {total_mod_label}:     {self._colorize(str(stats.get('total_modifications', 0)), Colors.GREEN)}",
            f"  {unique_rules_label}:     {self._colorize(str(stats.get('unique_rules', 0)), Colors.GREEN)}",
            f"  {unique_depts_label}:     {self._colorize(str(stats.get('unique_departments', 0)), Colors.GREEN)}",
            f"  {total_issues_label}:     {self._colorize(str(stats.get('total_issues_aligned', 0)), Colors.GREEN)}",
            f"  {avg_issues_label}: {self._colorize(f'{avg_issues:.2f}', Colors.GREEN)}",
        ]

        for line in stats_lines:
            print(line)

        print()

    def print_top_patterns(self, patterns: List[Dict[str, Any]], top_n: int = 10) -> None:
        """打印 Top 反模式排行榜"""
        print(self._colorize(self._bold(self._tr('top_patterns')), Colors.RED))
        print()

        if not patterns:
            print(f"  {self._colorize(self._tr('no_patterns'), Colors.DIM)}")
            print()
            return

        # 表头 - 使用翻译
        rank_label = self._tr('rank')
        rule_id_label = self._tr('rule_id')
        type_label = self._tr('type')
        freq_label = self._tr('freq_correlation')
        severity_label = self._tr('severity')

        header = f"  {rank_label:<4} {rule_id_label:<12} {type_label:<22} {freq_label:<10} {severity_label:<8}"
        print(self._colorize(header, Colors.WHITE))
        print(self._colorize("  " + "-" * 60, Colors.DIM))

        # 模式类型映射
        pattern_type_map = {
            'frequent_modification': self._tr('pattern_high_freq'),
            'issue_correlated': self._tr('pattern_issue_correlated'),
            'department_concentrated': self._tr('pattern_dept_concentrated'),
        }

        for idx, pattern in enumerate(patterns[:top_n], 1):
            rule_id = pattern.get('rule_id', 'unknown')[:10]
            pattern_type_key = pattern.get('pattern_type', '')
            pattern_type = pattern_type_map.get(pattern_type_key, pattern_type_key)[:20]
            freq = pattern.get('frequency', pattern.get('issue_correlation', 0))
            severity = pattern.get('severity_score', 0)

            # 根据严重度选择颜色
            if severity >= 10:
                color = Colors.RED
            elif severity >= 5:
                color = Colors.YELLOW
            else:
                color = Colors.GREEN

            row = f"  {idx:<4} {rule_id:<12} {pattern_type:<22} {freq:<10.2f} {severity:<8.2f}"
            print(self._colorize(row, color))

        print()

    def print_heatmap_text(
        self,
        matrix: Dict[str, Dict[str, int]],
        threshold: int = 3
    ) -> None:
        """打印热力图文字版"""
        print(self._colorize(self._bold(self._tr('heatmap')), Colors.MAGENTA))
        print()

        if not matrix:
            print(f"  {self._colorize(self._tr('no_data'), Colors.DIM)}")
            print()
            return

        # 获取所有规则和问题类型
        rules = sorted(matrix.keys())
        if not rules:
            print(f"  {self._colorize(self._tr('no_data'), Colors.DIM)}")
            print()

        # 找到所有问题类型
        all_issue_types = set()
        for rule_data in matrix.values():
            all_issue_types.update(rule_data.keys())
        issue_types = sorted(all_issue_types)

        # 打印表头
        rule_label = self._tr('rule_id')
        header = "  " + rule_label.ljust(12)
        for it in issue_types[:8]:  # 限制列数
            header += it[:6].center(8)
        print(self._colorize(header, Colors.WHITE))

        # 打印数据行
        for rule_id in rules[:15]:  # 限制行数
            rule_data = matrix.get(rule_id, {})
            row = f"  {rule_id[:10].ljust(12)}"
            for it in issue_types[:8]:
                count = rule_data.get(it, 0)
                # 根据数量选择颜色
                if count == 0:
                    cell = self._colorize("·".center(8), Colors.DIM)
                elif count < threshold:
                    cell = self._colorize(str(count).center(8), Colors.GREEN)
                elif count < threshold * 2:
                    cell = self._colorize(str(count).center(8), Colors.YELLOW)
                else:
                    cell = self._colorize(str(count).center(8), Colors.RED)
                row += cell
            print(row)

        print()

    def print_recommendations(self, patterns: List[Dict[str, Any]]) -> None:
        """打印建议整改清单"""
        print(self._colorize(self._bold(self._tr('recommendations')), Colors.CYAN))
        print()

        if not patterns:
            print(f"  {self._colorize(self._tr('no_recommendations'), Colors.DIM)}")
            print()
            return

        recommendations = self._generate_recommendations(patterns)
        for idx, rec in enumerate(recommendations[:5], 1):
            priority_marker = self._colorize("●", Colors.RED if rec['priority'] == 'high' else Colors.YELLOW)
            print(f"  {priority_marker} {self._bold(rec['rule_id'])}: {rec['suggestion']}")
            print(f"     {self._tr('reason')}: {rec['reason']}")
            print()

    def _generate_recommendations(self, patterns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """生成整改建议"""
        recommendations = []

        for pattern in patterns:
            pattern_type = pattern.get('pattern_type', '')
            rule_id = pattern.get('rule_id', '')
            severity = pattern.get('severity_score', 0)

            if pattern_type == 'frequent_modification':
                freq = pattern.get('frequency', 0)
                recommendations.append({
                    'rule_id': rule_id,
                    'priority': 'high' if severity >= 10 else 'medium',
                    'suggestion': self._tr('check_rule_freq').format(rule_id=rule_id),
                    'reason': self._tr('check_rule_freq_reason').format(frequency=freq)
                })
            elif pattern_type == 'issue_correlated':
                confidence = pattern.get('issue_correlation', 0)
                recommendations.append({
                    'rule_id': rule_id,
                    'priority': 'high' if severity >= 10 else 'medium',
                    'suggestion': self._tr('analyze_rule_issue').format(rule_id=rule_id),
                    'reason': self._tr('analyze_rule_issue_reason').format(confidence=confidence)
                })
            elif pattern_type == 'department_concentrated':
                dept = pattern.get('department', '未知')
                concentration = pattern.get('issue_correlation', 0)
                recommendations.append({
                    'rule_id': rule_id,
                    'priority': 'medium',
                    'suggestion': self._tr('check_dept_usage').format(rule_id=rule_id, dept=dept),
                    'reason': self._tr('check_dept_usage_reason').format(dept=dept, concentration=concentration)
                })

        # 按优先级排序
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(key=lambda x: priority_order.get(x['priority'], 2))

        return recommendations

    def print_alignment_summary(self, aligned_stats: Dict[str, Any]) -> None:
        """打印对齐摘要"""
        print(self._colorize(self._bold(self._tr('alignment_summary')), Colors.GREEN))
        print()

        mods_with_issues = aligned_stats.get('modifications_with_issues', 0)
        total_mods = aligned_stats.get('total_modifications', 0)
        total_issues = aligned_stats.get('total_issues_aligned', 0)

        if total_mods > 0:
            ratio = mods_with_issues / total_mods * 100
            ratio_color = Colors.GREEN if ratio < 30 else Colors.YELLOW if ratio < 60 else Colors.RED
            ratio_label = self._tr('mods_with_issues_ratio')
            print(f"  {ratio_label}: {self._colorize(f'{ratio:.1f}%', ratio_color)}")
        else:
            print(f"  {self._colorize(self._tr('no_data'), Colors.DIM)}")

        issues_count_label = self._tr('total_issues_aligned_count')
        print(f"  {issues_count_label}: {self._colorize(str(total_issues), Colors.CYAN)}")
        print()

    def export_json(self, data: Dict[str, Any]) -> str:
        """导出为 JSON 格式"""
        return json.dumps(data, ensure_ascii=False, indent=2)

    def print_json_output(self, data: Dict[str, Any]) -> None:
        """打印 JSON 格式输出"""
        print(self.export_json(data))