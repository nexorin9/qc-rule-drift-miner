"""
离群规则识别器
使用 Z-score 和 IQR 方法识别异常频繁修改或异常高问题关联的规则
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
import numpy as np
import logging

logger = logging.getLogger("qc_rule_drift")


@dataclass
class OutlierRecord:
    """离群规则记录"""
    rule_id: str
    department: Optional[str] = None
    # 原始指标
    modification_count: int = 0
    issue_count: int = 0
    issue_correlation: float = 0.0
    risk_score: float = 0.0
    # 统计值
    z_score_modify: float = 0.0
    z_score_issue: float = 0.0
    z_score_risk: float = 0.0
    iqr_modify: float = 0.0
    iqr_issue: float = 0.0
    iqr_risk: float = 0.0
    # 离群标记
    is_outlier_zscore: bool = False
    is_outlier_iqr: bool = False
    is_outlier_any: bool = False
    # 离群原因
    outlier_reasons: List[str] = field(default_factory=list)
    # 分类
    category: str = "normal"  # "normal", "mild_outlier", "severe_outlier"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "department": self.department,
            "modification_count": self.modification_count,
            "issue_count": self.issue_count,
            "issue_correlation": round(self.issue_correlation, 4),
            "risk_score": round(self.risk_score, 4),
            "z_score_modify": round(self.z_score_modify, 4),
            "z_score_issue": round(self.z_score_issue, 4),
            "z_score_risk": round(self.z_score_risk, 4),
            "iqr_modify": round(self.iqr_modify, 4),
            "iqr_issue": round(self.iqr_issue, 4),
            "iqr_risk": round(self.iqr_risk, 4),
            "is_outlier_zscore": self.is_outlier_zscore,
            "is_outlier_iqr": self.is_outlier_iqr,
            "is_outlier_any": self.is_outlier_any,
            "outlier_reasons": self.outlier_reasons,
            "category": self.category,
        }


@dataclass
class OutlierStatistics:
    """离群检测统计信息"""
    total_rules: int = 0
    outlier_count_zscore: int = 0
    outlier_count_iqr: int = 0
    outlier_count_any: int = 0
    severe_outlier_count: int = 0
    # Z-score 统计
    zscore_mean_modify: float = 0.0
    zscore_std_modify: float = 0.0
    zscore_mean_issue: float = 0.0
    zscore_std_issue: float = 0.0
    zscore_mean_risk: float = 0.0
    zscore_std_risk: float = 0.0
    # IQR 统计
    iqr_q1_modify: float = 0.0
    iqr_q3_modify: float = 0.0
    iqr_q1_issue: float = 0.0
    iqr_q3_issue: float = 0.0
    iqr_q1_risk: float = 0.0
    iqr_q3_risk: float = 0.0
    # 阈值
    zscore_threshold: float = 2.0
    iqr_multiplier: float = 1.5

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_rules": self.total_rules,
            "outlier_count_zscore": self.outlier_count_zscore,
            "outlier_count_iqr": self.outlier_count_iqr,
            "outlier_count_any": self.outlier_count_any,
            "severe_outlier_count": self.severe_outlier_count,
            "zscore_threshold": self.zscore_threshold,
            "iqr_multiplier": self.iqr_multiplier,
            "zscore_distribution": {
                "mean_modify": round(self.zscore_mean_modify, 4),
                "std_modify": round(self.zscore_std_modify, 4),
                "mean_issue": round(self.zscore_mean_issue, 4),
                "std_issue": round(self.zscore_std_issue, 4),
                "mean_risk": round(self.zscore_mean_risk, 4),
                "std_risk": round(self.zscore_std_risk, 4),
            },
            "iqr_bounds": {
                "modify": {"Q1": round(self.iqr_q1_modify, 4), "Q3": round(self.iqr_q3_modify, 4)},
                "issue": {"Q1": round(self.iqr_q1_issue, 4), "Q3": round(self.iqr_q3_issue, 4)},
                "risk": {"Q1": round(self.iqr_q1_risk, 4), "Q3": round(self.iqr_q3_risk, 4)},
            },
        }


class OutlierDetector:
    """离群规则检测器"""

    def __init__(
        self,
        zscore_threshold: float = 2.0,
        iqr_multiplier: float = 1.5
    ):
        """
        初始化离群检测器

        Args:
            zscore_threshold: Z-score 阈值，超过此值视为离群（默认 2.0）
            iqr_multiplier: IQR 倍数，用于计算上界 Q3 + multiplier*IQR（默认 1.5）
        """
        self.zscore_threshold = zscore_threshold
        self.iqr_multiplier = iqr_multiplier
        self._outlier_records: List[OutlierRecord] = []
        self._statistics: Optional[OutlierStatistics] = None
        self._audit_records: List[Dict[str, Any]] = []
        self._issue_records: List[Dict[str, Any]] = []
        self._rule_metrics: Dict[str, Dict[str, Any]] = {}

    def set_audit_records(self, records: List[Dict[str, Any]]) -> None:
        """设置审计记录"""
        self._audit_records = records
        self._calculate_rule_metrics()

    def set_issue_records(self, records: List[Dict[str, Any]]) -> None:
        """设置问题记录"""
        self._issue_records = records
        self._calculate_rule_metrics()

    def _calculate_rule_metrics(self) -> None:
        """计算每个规则的指标"""
        if not self._audit_records:
            return

        # 统计每个规则的修改次数和涉及部门
        rule_mod_count: Dict[str, int] = defaultdict(int)
        rule_depts: Dict[str, List[str]] = defaultdict(list)

        for record in self._audit_records:
            rule_id = record.get("rule_id", "")
            department = record.get("department", "")
            rule_mod_count[rule_id] += 1
            if department:
                rule_depts[rule_id].append(department)

        # 统计每个规则的问题数量
        rule_issue_count: Dict[str, int] = defaultdict(int)
        for record in self._issue_records:
            rule_id = record.get("rule_id", "")
            if rule_id:
                rule_issue_count[rule_id] += 1

        # 计算问题关联度（问题数 / 修改次数）
        self._rule_metrics = {}
        all_rule_ids = set(rule_mod_count.keys()) | set(rule_issue_count.keys())

        for rule_id in all_rule_ids:
            mod_count = rule_mod_count.get(rule_id, 0)
            issue_count = rule_issue_count.get(rule_id, 0)
            depts = rule_depts.get(rule_id, [])

            # 问题关联度：问题数与修改次数的比值（平滑处理）
            issue_correlation = issue_count / (mod_count + 1)

            # 风险评分：修改次数 * 问题关联度
            risk_score = mod_count * issue_correlation

            self._rule_metrics[rule_id] = {
                "modification_count": mod_count,
                "issue_count": issue_count,
                "issue_correlation": issue_correlation,
                "risk_score": risk_score,
                "departments": list(set(depts)),
            }

    def detect_zscore_outliers(
        self,
        metric: str = "modification_count"
    ) -> List[OutlierRecord]:
        """
        使用 Z-score 方法检测离群值

        Args:
            metric: 指标类型 ("modification_count", "issue_count", "issue_correlation", "risk_score")

        Returns:
            离群规则列表
        """
        if not self._rule_metrics:
            return []

        values = np.array([
            m[metric] for m in self._rule_metrics.values()
        ], dtype=float)

        if len(values) < 2:
            return []

        mean_val = np.mean(values)
        std_val = np.std(values)

        # 避免除以零
        if std_val < 1e-10:
            std_val = 1.0

        zscore_key = f"z_score_{metric.split('_')[0] if 'count' in metric else metric.split('_')[0]}"

        outliers = []
        for rule_id, metrics in self._rule_metrics.items():
            value = metrics[metric]
            z_score = (value - mean_val) / std_val

            record = self._get_or_create_record(rule_id)
            if hasattr(record, zscore_key.replace("z_score_", "z_score_")):
                setattr(record, zscore_key.replace("z_score_", "z_score_") if "count" in zscore_key else zscore_key, z_score)

            # 判断是否离群
            if abs(z_score) > self.zscore_threshold:
                if not record.is_outlier_zscore:
                    record.is_outlier_zscore = True
                    record.is_outlier_any = True
                    record.outlier_reasons.append(
                        f"Z-score {metric}={z_score:.2f} (阈值>{self.zscore_threshold})"
                    )

        return outliers

    def detect_iqr_outliers(
        self,
        metric: str = "modification_count"
    ) -> List[OutlierRecord]:
        """
        使用 IQR（四分位距）方法检测离群值

        Args:
            metric: 指标类型 ("modification_count", "issue_count", "issue_correlation", "risk_score")

        Returns:
            离群规则列表
        """
        if not self._rule_metrics:
            return []

        values = np.array([
            m[metric] for m in self._rule_metrics.values()
        ], dtype=float)

        if len(values) < 4:
            return []

        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)
        iqr = q3 - q1

        # 计算上界（只检测上界，下界通常不重要）
        upper_bound = q3 + self.iqr_multiplier * iqr

        iqr_key = f"iqr_{metric.split('_')[0] if 'count' in metric else metric.split('_')[0]}"

        for rule_id, metrics in self._rule_metrics.items():
            value = metrics[metric]
            # 计算标准化 IQR 值（类似 Z-score，但基于 IQR）
            normalized_iqr = (value - q3) / iqr if iqr > 0 else 0

            record = self._get_or_create_record(rule_id)

            # 设置 IQR 标准化值
            if "count" in metric:
                setattr(record, f"iqr_{metric.split('_')[0]}", normalized_iqr)
            else:
                setattr(record, f"iqr_{metric.split('_')[0]}", normalized_iqr)

            # 判断是否离群
            if value > upper_bound:
                if not record.is_outlier_iqr:
                    record.is_outlier_iqr = True
                    record.is_outlier_any = True
                    record.outlier_reasons.append(
                        f"IQR {metric}={value:.2f} > 上界={upper_bound:.2f}"
                    )

        return []

    def _get_or_create_record(self, rule_id: str) -> OutlierRecord:
        """获取或创建离群记录"""
        for record in self._outlier_records:
            if record.rule_id == rule_id:
                return record

        metrics = self._rule_metrics.get(rule_id, {})
        depts = metrics.get("departments", [])

        record = OutlierRecord(
            rule_id=rule_id,
            department=", ".join(depts) if len(depts) == 1 else (depts[0] if depts else None),
            modification_count=metrics.get("modification_count", 0),
            issue_count=metrics.get("issue_count", 0),
            issue_correlation=metrics.get("issue_correlation", 0.0),
            risk_score=metrics.get("risk_score", 0.0),
        )
        self._outlier_records.append(record)
        return record

    def detect_all_outliers(
        self,
        zscore_threshold: Optional[float] = None,
        iqr_multiplier: Optional[float] = None
    ) -> List[OutlierRecord]:
        """
        执行全部离群检测（Z-score + IQR）

        Args:
            zscore_threshold: Z-score 阈值覆盖
            iqr_multiplier: IQR 倍数覆盖

        Returns:
            所有离群规则列表
        """
        if zscore_threshold is not None:
            self.zscore_threshold = zscore_threshold
        if iqr_multiplier is not None:
            self.iqr_multiplier = iqr_multiplier

        logger.info("开始离群规则检测...")

        # 清空之前的检测结果
        self._outlier_records = []

        # 重新计算指标
        self._calculate_rule_metrics()

        metrics_to_check = [
            "modification_count",
            "issue_count",
            "issue_correlation",
            "risk_score"
        ]

        for metric in metrics_to_check:
            logger.debug(f"检测 {metric} 的离群值...")
            self.detect_zscore_outliers(metric)
            self.detect_iqr_outliers(metric)

        # 计算统计信息
        self._calculate_statistics()

        # 分类离群程度
        self._categorize_outliers()

        # 按离群程度排序
        self._outlier_records.sort(
            key=lambda r: (
                0 if not r.is_outlier_any else
                (2 if r.category == "severe_outlier" else 1),
                -(r.z_score_risk + r.iqr_risk)
            ),
            reverse=True
        )

        outlier_count = sum(1 for r in self._outlier_records if r.is_outlier_any)
        logger.info(f"离群检测完成，发现 {outlier_count} 个离群规则")

        return self._outlier_records

    def _calculate_statistics(self) -> None:
        """计算离群检测统计信息"""
        if not self._outlier_records:
            return

        values_modify = np.array([r.modification_count for r in self._outlier_records], dtype=float)
        values_issue = np.array([r.issue_count for r in self._outlier_records], dtype=float)
        values_risk = np.array([r.risk_score for r in self._outlier_records], dtype=float)

        self._statistics = OutlierStatistics(
            total_rules=len(self._outlier_records),
            outlier_count_zscore=sum(1 for r in self._outlier_records if r.is_outlier_zscore),
            outlier_count_iqr=sum(1 for r in self._outlier_records if r.is_outlier_iqr),
            outlier_count_any=sum(1 for r in self._outlier_records if r.is_outlier_any),
            severe_outlier_count=sum(1 for r in self._outlier_records if r.category == "severe_outlier"),
            zscore_mean_modify=float(np.mean(values_modify)),
            zscore_std_modify=float(np.std(values_modify)),
            zscore_mean_issue=float(np.mean(values_issue)),
            zscore_std_issue=float(np.std(values_issue)),
            zscore_mean_risk=float(np.mean(values_risk)),
            zscore_std_risk=float(np.std(values_risk)),
            iqr_q1_modify=float(np.percentile(values_modify, 25)),
            iqr_q3_modify=float(np.percentile(values_modify, 75)),
            iqr_q1_issue=float(np.percentile(values_issue, 25)),
            iqr_q3_issue=float(np.percentile(values_issue, 75)),
            iqr_q1_risk=float(np.percentile(values_risk, 25)),
            iqr_q3_risk=float(np.percentile(values_risk, 75)),
            zscore_threshold=self.zscore_threshold,
            iqr_multiplier=self.iqr_multiplier,
        )

    def _categorize_outliers(self) -> None:
        """分类离群程度"""
        for record in self._outlier_records:
            if not record.is_outlier_any:
                record.category = "normal"
            elif record.z_score_risk > 3.0 or record.iqr_risk > 2.0:
                record.category = "severe_outlier"
            else:
                record.category = "mild_outlier"

    def get_outlier_rules(
        self,
        min_severity: str = "mild"
    ) -> List[OutlierRecord]:
        """
        获取离群规则列表

        Args:
            min_severity: 最小严重程度 ("mild", "severe")

        Returns:
            离群规则列表
        """
        if min_severity == "severe":
            return [r for r in self._outlier_records if r.category == "severe_outlier"]
        elif min_severity == "mild":
            return [r for r in self._outlier_records if r.is_outlier_any]
        else:
            return self._outlier_records

    def get_normal_rules(self) -> List[OutlierRecord]:
        """获取正常规则列表"""
        return [r for r in self._outlier_records if not r.is_outlier_any]

    def get_statistics(self) -> Dict[str, Any]:
        """获取离群检测统计信息"""
        if self._statistics:
            return self._statistics.to_dict()
        return {}

    def get_visualization_data(self) -> Dict[str, Any]:
        """
        获取可视化数据（正常 vs 离群对比）

        Returns:
            包含可视化所需数据的字典
        """
        outliers = [r for r in self._outlier_records if r.is_outlier_any]
        normal = [r for r in self._outlier_records if not r.is_outlier_any]

        # 按风险评分分组
        all_scores = [r.risk_score for r in self._outlier_records]
        min_score, max_score = min(all_scores) if all_scores else (0, 1), max(all_scores) if all_scores else (0, 1)

        # 分布桶
        bucket_size = (max_score - min_score) / 10 if max_score > min_score else 1
        buckets = [min_score + i * bucket_size for i in range(11)]

        def get_bucket(score: float) -> float:
            return buckets[min(int((score - min_score) / bucket_size), 10)] if bucket_size > 0 else min_score

        outlier_buckets = defaultdict(int)
        normal_buckets = defaultdict(int)
        for r in outliers:
            outlier_buckets[get_bucket(r.risk_score)] += 1
        for r in normal:
            normal_buckets[get_bucket(r.risk_score)] += 1

        # 按 rule_id 分组的数据（用于散点图）
        scatter_data = []
        for r in self._outlier_records:
            scatter_data.append({
                "rule_id": r.rule_id,
                "department": r.department,
                "modification_count": r.modification_count,
                "issue_count": r.issue_count,
                "risk_score": r.risk_score,
                "category": r.category,
                "is_outlier": r.is_outlier_any,
            })

        # 统计摘要
        summary = {
            "total_rules": len(self._outlier_records),
            "outlier_count": len(outliers),
            "normal_count": len(normal),
            "severe_count": sum(1 for r in outliers if r.category == "severe_outlier"),
            "mild_count": sum(1 for r in outliers if r.category == "mild_outlier"),
        }

        # Z-score vs IQR 离群对比
        zscore_only = [r for r in outliers if r.is_outlier_zscore and not r.is_outlier_iqr]
        iqr_only = [r for r in outliers if r.is_outlier_iqr and not r.is_outlier_zscore]
        both = [r for r in outliers if r.is_outlier_zscore and r.is_outlier_iqr]

        detection_overlap = {
            "zscore_only": len(zscore_only),
            "iqr_only": len(iqr_only),
            "both": len(both),
        }

        return {
            "summary": summary,
            "detection_overlap": detection_overlap,
            "distribution": {
                "buckets": [round(b, 2) for b in buckets],
                "outlier_counts": [outlier_buckets[b] for b in buckets],
                "normal_counts": [normal_buckets[b] for b in buckets],
            },
            "scatter": scatter_data,
            "top_outliers": [
                r.to_dict() for r in self._outlier_records[:20] if r.is_outlier_any
            ],
        }

    def export_outliers_json(self) -> List[Dict[str, Any]]:
        """导出离群规则为 JSON"""
        return [r.to_dict() for r in self._outlier_records]

    def get_comparison_table(self) -> List[Dict[str, Any]]:
        """
        获取正常 vs 离群对比表数据

        Returns:
            对比表数据
        """
        outliers = self.get_outlier_rules(min_severity="mild")
        normal = self.get_normal_rules()

        def avg(lst: List[float]) -> float:
            return sum(lst) / len(lst) if lst else 0.0

        def median(lst: List[float]) -> float:
            sorted_lst = sorted(lst)
            n = len(sorted_lst)
            if n == 0:
                return 0.0
            if n % 2 == 0:
                return (sorted_lst[n//2-1] + sorted_lst[n//2]) / 2
            return sorted_lst[n//2]

        outlier_modify = [r.modification_count for r in outliers]
        outlier_issue = [r.issue_count for r in outliers]
        outlier_risk = [r.risk_score for r in outliers]
        normal_modify = [r.modification_count for r in normal]
        normal_issue = [r.issue_count for r in normal]
        normal_risk = [r.risk_score for r in normal]

        return {
            "metrics": {
                "modification_count": {
                    "outlier_avg": round(avg(outlier_modify), 2),
                    "outlier_median": round(median(outlier_modify), 2),
                    "normal_avg": round(avg(normal_modify), 2),
                    "normal_median": round(median(normal_modify), 2),
                    "ratio": round(avg(outlier_modify) / avg(normal_modify) if avg(normal_modify) > 0 else 0, 2),
                },
                "issue_count": {
                    "outlier_avg": round(avg(outlier_issue), 2),
                    "outlier_median": round(median(outlier_issue), 2),
                    "normal_avg": round(avg(normal_issue), 2),
                    "normal_median": round(median(normal_issue), 2),
                    "ratio": round(avg(outlier_issue) / avg(normal_issue) if avg(normal_issue) > 0 else 0, 2),
                },
                "risk_score": {
                    "outlier_avg": round(avg(outlier_risk), 2),
                    "outlier_median": round(median(outlier_risk), 2),
                    "normal_avg": round(avg(normal_risk), 2),
                    "normal_median": round(median(normal_risk), 2),
                    "ratio": round(avg(outlier_risk) / avg(normal_risk) if avg(normal_risk) > 0 else 0, 2),
                },
            },
            "outlier_rules": [r.rule_id for r in outliers[:10]],
            "normal_rules_sample": [r.rule_id for r in normal[:10]],
        }