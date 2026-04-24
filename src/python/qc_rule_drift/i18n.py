"""
国际化支持模块
支持中文/英文双语输出
"""

from typing import Dict, Optional
import os

# 语言映射
LANG_MAP = {
    'zh': 'zh',
    'en': 'en',
    'zh-CN': 'zh',
    'en-US': 'en',
}

# 默认语言
DEFAULT_LANG = 'zh'

# 翻译字典
TRANSLATIONS: Dict[str, Dict[str, str]] = {
    'zh': {
        # CLI Reporter
        'overview': '【概览统计】',
        'top_patterns': '【Top 反模式排行榜】',
        'heatmap': '【问题类型 × 规则 热力图】',
        'recommendations': '【整改建议】',
        'alignment_summary': '【时序对齐摘要】',
        'no_data': '无数据',
        'no_patterns': '未检测到反模式',
        'no_recommendations': '暂无建议',

        # Summary stats
        'total_modifications': '总修改次数',
        'unique_rules': '涉及规则数',
        'unique_departments': '涉及部门数',
        'total_issues_aligned': '关联问题数',
        'avg_issues_per_mod': '平均每修改关联问题',

        # Report header
        'report_title': '质控规则漂移分析报告',

        # Change types
        'change_type_add': '增加',
        'change_type_modify': '修改',
        'change_type_delete': '删除',

        # Pattern types
        'pattern_high_freq': '高频修改',
        'pattern_issue_correlated': '问题关联',
        'pattern_dept_concentrated': '部门集中',

        # Recommendations
        'check_rule_freq': '检查规则 {rule_id} 频繁修改的原因，评估是否需要锁定该规则',
        'check_rule_freq_reason': '该规则被修改 {frequency} 次，可能存在配置不稳定问题',
        'analyze_rule_issue': '分析规则 {rule_id} 与问题的关联性，考虑优化规则逻辑',
        'analyze_rule_issue_reason': '该规则修改与问题发生的置信度为 {confidence:.2f}',
        'check_dept_usage': '检查部门 {dept} 对规则 {rule_id} 的使用方式',
        'check_dept_usage_reason': '该部门规则修改集中度为 {concentration:.1%}',

        # Alignment
        'mods_with_issues_ratio': '修改后有关联问题的比例',
        'total_issues_aligned_count': '关联问题总数',

        # Table headers
        'rank': '排名',
        'rule_id': '规则ID',
        'type': '类型',
        'freq_correlation': '频次/关联',
        'severity': '严重度',

        # Progress messages
        'parsing_audit_log': '解析审计日志',
        'parsing_issues': '解析问题记录',
        'time_alignment': '时间对齐',
        'apriori_mining': 'Apriori 挖掘',
        'pattern_detection': '反模式检测',
        'rule_change_analysis': '规则变更分析',
        'heatmap_generation': '生成热力图数据',
        'analysis_complete': '分析完成',
        'json_saved': 'JSON 结果已保存到',
        'html_saved': 'HTML 报告已保存到',
    },
    'en': {
        # CLI Reporter
        'overview': '[Overview Statistics]',
        'top_patterns': '[Top Anti-Patterns Ranking]',
        'heatmap': '[Issue Type × Rule Heatmap]',
        'recommendations': '[Recommendations]',
        'alignment_summary': '[Time Alignment Summary]',
        'no_data': 'No data',
        'no_patterns': 'No patterns detected',
        'no_recommendations': 'No recommendations',

        # Summary stats
        'total_modifications': 'Total modifications',
        'unique_rules': 'Rules involved',
        'unique_departments': 'Departments involved',
        'total_issues_aligned': 'Aligned issues',
        'avg_issues_per_mod': 'Avg issues per modification',

        # Report header
        'report_title': 'QC Rule Drift Analysis Report',

        # Change types
        'change_type_add': 'add',
        'change_type_modify': 'modify',
        'change_type_delete': 'delete',

        # Pattern types
        'pattern_high_freq': 'High Frequency Modification',
        'pattern_issue_correlated': 'Issue Correlated',
        'pattern_dept_concentrated': 'Department Concentrated',

        # Recommendations
        'check_rule_freq': 'Investigate frequent modifications of rule {rule_id}, consider locking the rule',
        'check_rule_freq_reason': 'This rule was modified {frequency} times, may indicate configuration instability',
        'analyze_rule_issue': 'Analyze correlation between rule {rule_id} and issues, consider optimizing rule logic',
        'analyze_rule_issue_reason': 'Confidence of correlation between rule modification and issue occurrence is {confidence:.2f}',
        'check_dept_usage': 'Review usage of rule {rule_id} by department {dept}',
        'check_dept_usage_reason': 'Department rule modification concentration is {concentration:.1%}',

        # Alignment
        'mods_with_issues_ratio': 'Ratio of modifications with related issues',
        'total_issues_aligned_count': 'Total aligned issues',

        # Table headers
        'rank': 'Rank',
        'rule_id': 'Rule ID',
        'type': 'Type',
        'freq_correlation': 'Freq/Corr',
        'severity': 'Severity',

        # Progress messages
        'parsing_audit_log': 'Parsing audit log',
        'parsing_issues': 'Parsing issues',
        'time_alignment': 'Time alignment',
        'apriori_mining': 'Apriori mining',
        'pattern_detection': 'Pattern detection',
        'rule_change_analysis': 'Rule change analysis',
        'heatmap_generation': 'Generating heatmap data',
        'analysis_complete': 'Analysis complete',
        'json_saved': 'JSON result saved to',
        'html_saved': 'HTML report saved to',
    }
}


def get_translation(key: str, lang: str = DEFAULT_LANG) -> str:
    """获取翻译文本"""
    lang_code = LANG_MAP.get(lang, DEFAULT_LANG)
    return TRANSLATIONS.get(lang_code, TRANSLATIONS[DEFAULT_LANG]).get(key, key)


def t(key: str, lang: str = DEFAULT_LANG) -> str:
    """翻译文本的简写函数"""
    return get_translation(key, lang)


def set_lang(lang: str) -> str:
    """设置语言并返回语言代码"""
    return LANG_MAP.get(lang, DEFAULT_LANG)


class I18n:
    """国际化类"""

    def __init__(self, lang: str = DEFAULT_LANG):
        self.lang = set_lang(lang)
        self._translations = TRANSLATIONS[self.lang]

    def tr(self, key: str) -> str:
        """获取翻译"""
        return self._translations.get(key, key)

    def set_language(self, lang: str) -> None:
        """设置语言"""
        self.lang = set_lang(lang)
        self._translations = TRANSLATIONS[self.lang]

    def get_lang(self) -> str:
        """获取当前语言代码"""
        return self.lang


# 全局实例
_i18n: Optional[I18n] = None


def get_i18n(lang: str = DEFAULT_LANG) -> I18n:
    """获取全局 i18n 实例"""
    global _i18n
    if _i18n is None:
        _i18n = I18n(lang)
    return _i18n


def init_i18n(lang: str) -> I18n:
    """初始化 i18n 实例"""
    global _i18n
    _i18n = I18n(lang)
    return _i18n