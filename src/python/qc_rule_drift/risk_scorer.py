"""
风险评分模型
为每个规则计算风险评分，基于修改频率、问题关联度和问题严重度
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from collections import defaultdict
import logging

logger = logging.getLogger("qc_rule_drift")


@dataclass
class RiskScore:
    """单个规则的风险评分"""
    rule_id: str
    modify_freq: int = 0  # 修改频率
    issue_correlation: float = 0.0  # 问题关联度
    severity_sum: float = 0.0  # 严重度总和
    risk_score: float = 0.0  # 最终风险评分
    department: Optional[str] = None
    evidence: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "department": self.department,
            "modify_freq": self.modify_freq,
            "issue_correlation": round(self.issue_correlation, 4),
            "severity_sum": round(self.severity_sum, 4),
            "risk_score": round(self.risk_score, 4),
            "evidence": self.evidence,
        }


class RiskScorer:
    """风险评分器"""

    def __init__(
        self,
        w1: float = 0.3,
        w2: float = 0.4,
        w3: float = 0.3
    ):
        """
        初始化风险评分器

        Args:
            w1: 修改频率权重
            w2: 问题关联度权重
            w3: 严重度权重
        """
        self.w1 = w1
        self.w2 = w2
        self.w3 = w3
        self._scores: List[RiskScore] = []

    @property
    def weights(self) -> Dict[str, float]:
        """返回当前权重配置"""
        return {
            "w1_modify_freq": self.w1,
            "w2_issue_correlation": self.w2,
            "w3_severity": self.w3,
        }

    def set_weights(self, w1: float, w2: float, w3: float) -> None:
        """设置权重参数"""
        total = w1 + w2 + w3
        if abs(total - 1.0) > 0.001:
            logger.warning(f"权重和 {total} 不为 1，归一化处理")
        self.w1 = w1
        self.w2 = w2
        self.w3 = w3

    def calculate_risk_score(
        self,
        modify_freq: int,
        issue_correlation: float,
        severity_sum: float
    ) -> float:
        """
        计算风险评分: risk_score = w1*modify_freq + w2*issue_correlation + w3*severity

        Args:
            modify_freq: 修改频率
            issue_correlation: 问题关联度
            severity_sum: 严重度总和

        Returns:
            风险评分
        """
        # 归一化处理
        total = self.w1 + self.w2 + self.w3
        if total <= 0:
            total = 1.0

        w1_norm = self.w1 / total
        w2_norm = self.w2 / total
        w3_norm = self.w3 / total

        score = w1_norm * modify_freq + w2_norm * issue_correlation + w3_norm * severity_sum
        return score

    def score_rules(
        self,
        audit_records: List[Dict[str, Any]],
        issue_records: List[Dict[str, Any]],
        patterns: Optional[List[Dict[str, Any]]] = None
    ) -> List[RiskScore]:
        """
        对所有规则计算风险评分

        Args:
            audit_records: 审计记录列表
            issue_records: 问题记录列表
            patterns: 反模式检测结果（可选）

        Returns:
            按风险评分排序的规则列表
        """
        logger.info("开始计算风险评分...")

        # 统计每个规则的修改频率
        rule_freq: Dict[str, int] = defaultdict(int)
        rule_depts: Dict[str, List[str]] = defaultdict(list)

        for record in audit_records:
            rule_id = record.get("rule_id", "")
            department = record.get("department", "")
            if rule_id:
                rule_freq[rule_id] += 1
                if department:
                    rule_depts[rule_id].append(department)

        # 统计每个规则关联的问题严重度
        rule_severity: Dict[str, float] = defaultdict(float)
        for record in issue_records:
            rule_id = record.get("rule_id", "")
            severity = record.get("severity", 1)
            if isinstance(severity, str):
                severity = 1
            elif hasattr(severity, 'value'):
                severity = severity.value if isinstance(severity.value, int) else 1
            if rule_id:
                rule_severity[rule_id] += float(severity)

        # 从反模式中获取问题关联度
        rule_correlation: Dict[str, float] = defaultdict(float)
        if patterns:
            for p in patterns:
                rule_id = p.get("rule_id", "")
                correlation = p.get("issue_correlation", 0.0)
                if rule_id and correlation > rule_correlation[rule_id]:
                    rule_correlation[rule_id] = correlation

        # 计算风险评分
        self._scores = []
        for rule_id in set(list(rule_freq.keys()) + list(rule_severity.keys())):
            freq = rule_freq.get(rule_id, 0)
            correlation = rule_correlation.get(rule_id, 0.0)
            severity = rule_severity.get(rule_id, 0.0)

            # 归一化处理分数
            normalized_severity = min(severity / 100.0, 10.0)  # 限制最大值为10

            risk_score = self.calculate_risk_score(freq, correlation, normalized_severity)

            departments = list(set(rule_depts.get(rule_id, [])))
            dept_str = ", ".join(departments) if len(departments) <= 2 else f"{len(departments)} departments"

            score = RiskScore(
                rule_id=rule_id,
                modify_freq=freq,
                issue_correlation=correlation,
                severity_sum=severity,
                risk_score=risk_score,
                department=dept_str if departments else None,
                evidence=[
                    f"修改频率: {freq} 次",
                    f"问题关联度: {correlation:.4f}",
                    f"严重度总和: {severity:.2f}",
                    f"权重: w1={self.w1}, w2={self.w2}, w3={self.w3}",
                ]
            )
            self._scores.append(score)

        # 按风险评分排序
        self._scores.sort(key=lambda x: x.risk_score, reverse=True)
        logger.info(f"风险评分计算完成，共评估 {len(self._scores)} 条规则")
        return self._scores

    def get_top_risk_rules(self, n: int = 10) -> List[RiskScore]:
        """获取 Top N 高风险规则"""
        return self._scores[:n]

    def get_low_risk_rules(self, n: int = 10) -> List[RiskScore]:
        """获取低风险规则"""
        return self._scores[-n:] if len(self._scores) >= n else self._scores

    def get_risk_distribution(self) -> Dict[str, Any]:
        """获取风险分布统计"""
        if not self._scores:
            return {"high": 0, "medium": 0, "low": 0}

        scores = [s.risk_score for s in self._scores]
        if not scores:
            return {"high": 0, "medium": 0, "low": 0}

        # 使用四分位数划分
        sorted_scores = sorted(scores)
        q1 = sorted_scores[len(sorted_scores) // 4] if sorted_scores else 0
        q3 = sorted_scores[3 * len(sorted_scores) // 4] if sorted_scores else 0

        high = len([s for s in self._scores if s.risk_score >= q3])
        medium = len([s for s in self._scores if q1 <= s.risk_score < q3])
        low = len([s for s in self._scores if s.risk_score < q1])

        return {
            "high": high,
            "medium": medium,
            "low": low,
            "q1_threshold": round(q1, 4),
            "q3_threshold": round(q3, 4),
        }

    def export_scores_json(self) -> List[Dict[str, Any]]:
        """导出风险评分为 JSON"""
        return [s.to_dict() for s in self._scores]

    def get_summary(self) -> Dict[str, Any]:
        """获取风险评分摘要"""
        if not self._scores:
            return {"total_rules": 0}

        return {
            "total_rules": len(self._scores),
            "weights": self.weights,
            "distribution": self.get_risk_distribution(),
            "top_rules": [
                {"rule_id": s.rule_id, "risk_score": round(s.risk_score, 4)}
                for s in self.get_top_risk_rules(5)
            ],
        }