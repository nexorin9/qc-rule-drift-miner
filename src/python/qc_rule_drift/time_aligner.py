"""
时序对齐工具
将审计日志和质控问题记录对齐到统一时间轴
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple

from .audit_log_parser import AuditLogEntry, AuditLogParser
from .issue_tracker import IssueRecord, IssueTracker


@dataclass
class AlignedRecord:
    """对齐记录：一次规则修改及其关联的问题"""

    modification_id: str
    audit_entry: AuditLogEntry
    issues_in_window: List[IssueRecord] = field(default_factory=list)
    window_days: int = 7

    # 关联统计
    issue_count: int = 0
    issue_types: List[str] = field(default_factory=list)
    severity_scores: List[int] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "modification_id": self.modification_id,
            "rule_id": self.audit_entry.rule_id,
            "operator_id": self.audit_entry.operator_id,
            "timestamp": self.audit_entry.timestamp.isoformat(),
            "change_type": self.audit_entry.change_type.value,
            "window_days": self.window_days,
            "issue_count": self.issue_count,
            "issue_types": list(set(self.issue_types)),
            "severity_scores": self.severity_scores,
            "total_severity": sum(self.severity_scores),
            "issues": [
                {
                    "issue_id": i.issue_id,
                    "timestamp": i.timestamp.isoformat(),
                    "rule_id": i.rule_id,
                    "severity": i.severity.value,
                }
                for i in self.issues_in_window
            ],
        }


class TimeAligner:
    """时序对齐器"""

    def __init__(self, window_days: int = 7):
        self.window_days = window_days
        self.aligned_records: List[AlignedRecord] = []

    def align_by_time(
        self,
        audit_entries: List[AuditLogEntry],
        issue_records: List[IssueRecord],
        window_days: Optional[int] = None,
    ) -> List[AlignedRecord]:
        """
        将审计日志和质控问题记录按时间对齐

        对于每个规则修改记录，找出其之后 window_days 天内发生的所有问题
        """
        if window_days is None:
            window_days = self.window_days

        self.aligned_records = []

        for idx, audit_entry in enumerate(audit_entries):
            # 生成唯一ID
            mod_id = f"mod_{idx}_{audit_entry.rule_id}_{audit_entry.timestamp.strftime('%Y%m%d%H%M%S')}"

            # 查找时间窗口内的问题
            issues = self._find_issues_in_window(
                audit_entry.timestamp,
                issue_records,
                window_days,
                audit_entry.rule_id,
            )

            # 创建对齐记录
            aligned = AlignedRecord(
                modification_id=mod_id,
                audit_entry=audit_entry,
                issues_in_window=issues,
                window_days=window_days,
                issue_count=len(issues),
                issue_types=[i.issue_type for i in issues if i.issue_type],
                severity_scores=[i.severity.to_score() for i in issues],
            )

            self.aligned_records.append(aligned)

        return self.aligned_records

    def _find_issues_in_window(
        self,
        anchor_time: datetime,
        issue_records: List[IssueRecord],
        window_days: int,
        rule_id: Optional[str] = None,
    ) -> List[IssueRecord]:
        """查找时间窗口内的问题记录"""
        start_time = anchor_time
        end_time = anchor_time + timedelta(days=window_days)

        window_issues = []

        for issue in issue_records:
            # 检查是否在时间窗口内
            if not (start_time <= issue.timestamp <= end_time):
                continue

            # 如果指定了 rule_id，过滤匹配的问题
            if rule_id and issue.rule_id != rule_id:
                # 也接受与修改规则相关的问题（通过 issue_type 关联）
                pass

            window_issues.append(issue)

        return window_issues

    def sliding_window(
        self,
        audit_entries: List[AuditLogEntry],
        issue_records: List[IssueRecord],
        window_days: int = 7,
        slide_days: int = 1,
    ) -> List[Dict[str, Any]]:
        """
        滑动窗口分析

        在整个时间范围内滑动窗口，统计每个窗口内的修改和问题数量
        """
        if not audit_entries or not issue_records:
            return []

        # 确定时间范围
        all_times = [e.timestamp for e in audit_entries] + [r.timestamp for r in issue_records]
        min_time = min(all_times)
        max_time = max(all_times)

        windows: List[Dict[str, Any]] = []
        current_start = min_time

        while current_start <= max_time:
            current_end = current_start + timedelta(days=window_days)

            # 统计窗口内的修改数
            modifications = [
                e for e in audit_entries
                if current_start <= e.timestamp <= current_end
            ]

            # 统计窗口内的问题数
            issues = [
                r for r in issue_records
                if current_start <= r.timestamp <= current_end
            ]

            windows.append({
                "window_start": current_start.isoformat(),
                "window_end": current_end.isoformat(),
                "modification_count": len(modifications),
                "issue_count": len(issues),
                "rule_ids": list(set(e.rule_id for e in modifications)),
                "issue_types": list(set(r.issue_type for r in issues if r.issue_type)),
            })

            current_start += timedelta(days=slide_days)

        return windows

    def get_correlation_matrix(
        self,
        aligned_records: List[AlignedRecord],
    ) -> Dict[str, Any]:
        """
        生成关联矩阵

        返回每个规则ID对应的修改次数和关联问题数
        """
        rule_stats: Dict[str, Dict[str, Any]] = {}

        for record in aligned_records:
            rule_id = record.audit_entry.rule_id

            if rule_id not in rule_stats:
                rule_stats[rule_id] = {
                    "rule_id": rule_id,
                    "modification_count": 0,
                    "total_issues": 0,
                    "avg_issues_per_mod": 0.0,
                    "max_issues_single_mod": 0,
                    "change_types": {},
                }

            stats = rule_stats[rule_id]
            stats["modification_count"] += 1
            stats["total_issues"] += record.issue_count
            stats["max_issues_single_mod"] = max(
                stats["max_issues_single_mod"],
                record.issue_count
            )

            # 统计变更类型
            ct = record.audit_entry.change_type.value
            stats["change_types"][ct] = stats["change_types"].get(ct, 0) + 1

        # 计算平均值
        for stats in rule_stats.values():
            if stats["modification_count"] > 0:
                stats["avg_issues_per_mod"] = (
                    stats["total_issues"] / stats["modification_count"]
                )

        return rule_stats

    def find_high_impact_modifications(
        self,
        aligned_records: List[AlignedRecord],
        min_issue_count: int = 3,
    ) -> List[AlignedRecord]:
        """找出高影响修改（关联问题数超过阈值）"""
        return [
            r for r in aligned_records
            if r.issue_count >= min_issue_count
        ]

    def export_to_dict(self) -> List[Dict[str, Any]]:
        """导出所有对齐记录为字典"""
        return [record.to_dict() for record in self.aligned_records]

    def get_summary(self) -> Dict[str, Any]:
        """获取对齐摘要统计"""
        if not self.aligned_records:
            return {
                "total_modifications": 0,
                "modifications_with_issues": 0,
                "total_issues_aligned": 0,
                "avg_issues_per_mod": 0.0,
            }

        mods_with_issues = [r for r in self.aligned_records if r.issue_count > 0]
        total_issues = sum(r.issue_count for r in self.aligned_records)

        return {
            "total_modifications": len(self.aligned_records),
            "modifications_with_issues": len(mods_with_issues),
            "total_issues_aligned": total_issues,
            "avg_issues_per_mod": (
                total_issues / len(self.aligned_records)
                if self.aligned_records else 0.0
            ),
            "max_issues_single_mod": max(
                (r.issue_count for r in self.aligned_records),
                default=0
            ),
        }
