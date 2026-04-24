"""
反模式检测器
基于 Apriori 结果和统计方法检测规则漂移反模式
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from collections import defaultdict
import numpy as np
import logging

# 获取 logger
logger = logging.getLogger("qc_rule_drift")

from .apriori_engine import AssociationRule, AprioriEngine


@dataclass
class DriftPattern:
    """规则漂移反模式"""
    pattern_type: str  # "frequent_modification", "issue_correlated", "department_concentrated"
    rule_id: str
    department: Optional[str] = None
    frequency: int = 0
    issue_correlation: float = 0.0
    severity_score: float = 0.0
    description: str = ""
    evidence: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pattern_type": self.pattern_type,
            "rule_id": self.rule_id,
            "department": self.department,
            "frequency": self.frequency,
            "issue_correlation": round(self.issue_correlation, 4),
            "severity_score": round(self.severity_score, 4),
            "description": self.description,
            "evidence": self.evidence,
        }


class PatternDetector:
    """反模式检测器"""

    def __init__(self, apriori_engine: Optional[AprioriEngine] = None):
        self.apriori_engine = apriori_engine
        self._patterns: List[DriftPattern] = []
        self._audit_records: List[Dict[str, Any]] = []
        self._issue_records: List[Dict[str, Any]] = []

    def set_audit_records(self, records: List[Dict[str, Any]]) -> None:
        """设置审计记录"""
        self._audit_records = records

    def set_issue_records(self, records: List[Dict[str, Any]]) -> None:
        """设置问题记录"""
        self._issue_records = records

    def find_frequently_modified_rules(
        self,
        min_frequency: int = 3
    ) -> List[DriftPattern]:
        """检测高频修改规则"""
        # 按 rule_id 聚合修改次数
        rule_mod_count: Dict[str, int] = defaultdict(int)
        rule_depts: Dict[str, List[str]] = defaultdict(list)

        for record in self._audit_records:
            rule_id = record.get("rule_id", "")
            department = record.get("department", "")
            rule_mod_count[rule_id] += 1
            if department:
                rule_depts[rule_id].append(department)

        patterns = []
        for rule_id, count in rule_mod_count.items():
            if count >= min_frequency:
                departments = set(rule_depts[rule_id])
                dept_str = ", ".join(departments) if len(departments) <= 2 else f"{len(departments)} departments"

                pattern = DriftPattern(
                    pattern_type="frequent_modification",
                    rule_id=rule_id,
                    department=", ".join(departments) if len(departments) == 1 else None,
                    frequency=count,
                    description=f"规则 {rule_id} 在分析期间被修改 {count} 次",
                    evidence=[
                        f"修改频率: {count} 次",
                        f"涉及部门: {dept_str}",
                    ]
                )
                pattern.severity_score = self._calculate_severity(pattern)
                patterns.append(pattern)

        return sorted(patterns, key=lambda p: p.frequency, reverse=True)

    def find_issue_correlated_patterns(
        self,
        rules: Optional[List[AssociationRule]] = None
    ) -> List[DriftPattern]:
        """检测问题关联模式"""
        patterns = []

        if rules is None and self.apriori_engine:
            rules = self.apriori_engine.get_issue_correlation_rules()

        if not rules:
            return patterns

        for rule in rules:
            if not any("issue" in item or "has_issues" in item for item in rule.consequent):
                continue

            # 获取前件中的规则信息
            rule_ids = [item.replace("rule:", "") for item in rule.antecedent if item.startswith("rule:")]
            departments = [item.replace("dept:", "") for item in rule.antecedent if item.startswith("dept:")]

            for rule_id in rule_ids:
                pattern = DriftPattern(
                    pattern_type="issue_correlated",
                    rule_id=rule_id,
                    department=departments[0] if departments else None,
                    frequency=0,
                    issue_correlation=rule.confidence,
                    description=f"规则 {rule_id} 的修改与问题发生存在关联 (confidence={rule.confidence:.2f})",
                    evidence=[
                        f"置信度: {rule.confidence:.4f}",
                        f"提升度: {rule.lift:.4f}",
                        f"支持度: {rule.support:.4f}",
                    ]
                )
                pattern.severity_score = self._calculate_severity(pattern)
                patterns.append(pattern)

        return sorted(patterns, key=lambda p: p.issue_correlation, reverse=True)

    def find_department_concentrated_patterns(
        self,
        min_concentration: float = 0.5
    ) -> List[DriftPattern]:
        """检测部门集中度模式"""
        # 统计每个部门的规则修改次数
        dept_rule_count: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        dept_total: Dict[str, int] = defaultdict(int)

        for record in self._audit_records:
            rule_id = record.get("rule_id", "")
            department = record.get("department", "")
            if department and rule_id:
                dept_rule_count[department][rule_id] += 1
                dept_total[department] += 1

        patterns = []
        for department, rule_counts in dept_rule_count.items():
            total = dept_total[department]
            if total < 5:
                continue

            for rule_id, count in rule_counts.items():
                concentration = count / total
                if concentration >= min_concentration:
                    pattern = DriftPattern(
                        pattern_type="department_concentrated",
                        rule_id=rule_id,
                        department=department,
                        frequency=count,
                        issue_correlation=concentration,
                        description=f"部门 {department} 的规则 {rule_id} 修改集中度较高 ({concentration:.1%})",
                        evidence=[
                            f"部门: {department}",
                            f"该部门修改次数: {count}",
                            f"占该部门总修改: {concentration:.1%}",
                        ]
                    )
                    pattern.severity_score = self._calculate_severity(pattern)
                    patterns.append(pattern)

        return sorted(patterns, key=lambda p: p.severity_score, reverse=True)

    def detect_all(
        self,
        min_modify_freq: int = 3,
        min_concentration: float = 0.5
    ) -> List[DriftPattern]:
        """执行全部反模式检测"""
        logger.info("开始反模式检测...")
        self._patterns = []

        # 高频修改规则
        logger.debug(f"检测高频修改规则 (min_frequency={min_modify_freq})")
        freq_patterns = self.find_frequently_modified_rules(min_frequency=min_modify_freq)
        self._patterns.extend(freq_patterns)
        logger.info(f"发现 {len(freq_patterns)} 个高频修改规则")

        # 问题关联模式
        logger.debug("检测问题关联模式")
        issue_patterns = self.find_issue_correlated_patterns()
        self._patterns.extend(issue_patterns)
        logger.info(f"发现 {len(issue_patterns)} 个问题关联模式")

        # 部门集中度模式
        logger.debug(f"检测部门集中度模式 (min_concentration={min_concentration})")
        dept_patterns = self.find_department_concentrated_patterns(min_concentration=min_concentration)
        self._patterns.extend(dept_patterns)
        logger.info(f"发现 {len(dept_patterns)} 个部门集中度模式")

        logger.info(f"反模式检测完成，共 {len(self._patterns)} 个")
        return self._patterns

    def get_patterns_by_type(self, pattern_type: str) -> List[DriftPattern]:
        """按类型获取反模式"""
        return [p for p in self._patterns if p.pattern_type == pattern_type]

    def get_patterns_by_rule(self, rule_id: str) -> List[DriftPattern]:
        """按规则获取反模式"""
        return [p for p in self._patterns if p.rule_id == rule_id]

    def get_top_patterns(self, n: int = 10) -> List[DriftPattern]:
        """获取最严重的 Top N 反模式"""
        return sorted(self._patterns, key=lambda p: p.severity_score, reverse=True)[:n]

    def _calculate_severity(self, pattern: DriftPattern) -> float:
        """计算严重度评分: frequency * issue_correlation"""
        return pattern.frequency * max(pattern.issue_correlation, 0.1)

    def get_summary(self) -> Dict[str, Any]:
        """获取反模式检测摘要"""
        if not self._patterns:
            return {
                "total_patterns": 0,
                "by_type": {},
                "top_rules": [],
            }

        by_type: Dict[str, int] = defaultdict(int)
        for p in self._patterns:
            by_type[p.pattern_type] += 1

        top_rules = sorted(
            [(p.rule_id, p.severity_score) for p in self._patterns],
            key=lambda x: x[1],
            reverse=True
        )[:5]

        return {
            "total_patterns": len(self._patterns),
            "by_type": dict(by_type),
            "top_rules": top_rules,
        }

    def export_patterns_json(self) -> List[Dict[str, Any]]:
        """导出反模式为 JSON"""
        return [p.to_dict() for p in self._patterns]