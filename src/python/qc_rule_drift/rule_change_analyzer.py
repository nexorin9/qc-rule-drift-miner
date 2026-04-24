"""
规则变更分析器
分析规则变更的特征，识别激进变更和回归变更
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
from datetime import datetime, timedelta
import numpy as np


@dataclass
class RuleChange:
    """单次规则变更"""
    modification_id: str
    rule_id: str
    timestamp: datetime
    change_type: str
    department: Optional[str] = None
    operator_id: Optional[str] = None
    before_state: Optional[Dict[str, Any]] = None
    after_state: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "modification_id": self.modification_id,
            "rule_id": self.rule_id,
            "timestamp": self.timestamp.isoformat(),
            "change_type": self.change_type,
            "department": self.department,
            "operator_id": self.operator_id,
        }


@dataclass
class ChangeTypeDistribution:
    """变更类型分布统计"""
    add_count: int = 0
    modify_count: int = 0
    delete_count: int = 0
    total: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "add": self.add_count,
            "modify": self.modify_count,
            "delete": self.delete_count,
            "total": self.total,
            "add_ratio": self.add_count / self.total if self.total > 0 else 0,
            "modify_ratio": self.modify_count / self.total if self.total > 0 else 0,
            "delete_ratio": self.delete_count / self.total if self.total > 0 else 0,
        }


@dataclass
class RegressiveChange:
    """回归变更（修改后又改回）"""
    rule_id: str
    first_change_id: str
    second_change_id: str
    first_timestamp: datetime
    second_timestamp: datetime
    days_between: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "first_change_id": self.first_change_id,
            "second_change_id": self.second_change_id,
            "first_timestamp": self.first_timestamp.isoformat(),
            "second_timestamp": self.second_timestamp.isoformat(),
            "days_between": self.days_between,
        }


@dataclass
class AggressiveChangeBatch:
    """激进变更批次（短时间内多条规则同时修改）"""
    timestamp: datetime
    rule_ids: List[str]
    department: Optional[str]
    count: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "rule_ids": self.rule_ids,
            "department": self.department,
            "count": self.count,
        }


class RuleChangeAnalyzer:
    """规则变更分析器"""

    def __init__(self):
        self._changes: List[RuleChange] = []
        self._change_type_dist: Optional[ChangeTypeDistribution] = None
        self._regressive_changes: List[RegressiveChange] = []
        self._aggressive_batches: List[AggressiveChangeBatch] = []
        self._timeline: List[Dict[str, Any]] = []

    def load_changes(self, audit_records: List[Dict[str, Any]]) -> None:
        """从审计记录加载变更数据"""
        self._changes = []
        for record in audit_records:
            timestamp = record.get("timestamp")
            if isinstance(timestamp, str):
                timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))

            change = RuleChange(
                modification_id=record.get("modification_id", record.get("id", "")),
                rule_id=record.get("rule_id", ""),
                timestamp=timestamp or datetime.now(),
                change_type=record.get("change_type", "unknown"),
                department=record.get("department"),
                operator_id=record.get("operator_id"),
                before_state=record.get("before_state"),
                after_state=record.get("after_state"),
            )
            self._changes.append(change)

        self._changes.sort(key=lambda c: c.timestamp)

    def change_type_distribution(self) -> ChangeTypeDistribution:
        """计算变更类型分布"""
        counts = {"add": 0, "modify": 0, "delete": 0}
        for change in self._changes:
            ct = change.change_type.lower()
            if ct in counts:
                counts[ct] += 1
            elif "add" in ct or "new" in ct:
                counts["add"] += 1
            elif "mod" in ct or "edit" in ct or "update" in ct:
                counts["modify"] += 1
            elif "del" in ct or "remove" in ct:
                counts["delete"] += 1

        self._change_type_dist = ChangeTypeDistribution(
            add_count=counts["add"],
            modify_count=counts["modify"],
            delete_count=counts["delete"],
            total=len(self._changes)
        )
        return self._change_type_dist

    def detect_regressive_changes(self, max_days: int = 30) -> List[RegressiveChange]:
        """检测回归变更（规则被修改后又改回）"""
        self._regressive_changes = []

        # 按 rule_id 分组
        rule_changes: Dict[str, List[RuleChange]] = defaultdict(list)
        for change in self._changes:
            rule_changes[change.rule_id].append(change)

        for rule_id, changes in rule_changes.items():
            if len(changes) < 2:
                continue

            for i in range(len(changes) - 1):
                first = changes[i]
                second = changes[i + 1]
                days_diff = (second.timestamp - first.timestamp).days

                if 0 < days_diff <= max_days:
                    # 检查状态是否相反（add -> delete 或 modify -> modify 回滚）
                    regress_change = RegressiveChange(
                        rule_id=rule_id,
                        first_change_id=first.modification_id,
                        second_change_id=second.modification_id,
                        first_timestamp=first.timestamp,
                        second_timestamp=second.timestamp,
                        days_between=days_diff
                    )
                    self._regressive_changes.append(regress_change)

        return self._regressive_changes

    def detect_aggressive_changes(
        self,
        time_window_minutes: int = 60,
        min_batch_size: int = 3
    ) -> List[AggressiveChangeBatch]:
        """检测激进变更（短时间内多条规则同时修改）"""
        self._aggressive_batches = []

        if not self._changes:
            return self._aggressive_batches

        # 按部门分组分析
        dept_changes: Dict[str, List[RuleChange]] = defaultdict(list)
        for change in self._changes:
            if change.department:
                dept_changes[change.department].append(change)

        for department, changes in dept_changes.items():
            changes.sort(key=lambda c: c.timestamp)

            i = 0
            while i < len(changes):
                batch_start = changes[i].timestamp
                batch_rules = [changes[i].rule_id]

                j = i + 1
                while j < len(changes):
                    time_diff = (changes[j].timestamp - batch_start).total_seconds() / 60
                    if time_diff <= time_window_minutes:
                        batch_rules.append(changes[j].rule_id)
                        j += 1
                    else:
                        break

                if len(batch_rules) >= min_batch_size:
                    batch = AggressiveChangeBatch(
                        timestamp=batch_start,
                        rule_ids=list(set(batch_rules)),
                        department=department,
                        count=len(batch_rules)
                    )
                    self._aggressive_batches.append(batch)

                i = j if j > i else i + 1

        return self._aggressive_batches

    def generate_timeline(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """生成变更时间线"""
        changes = self._changes

        if start_time:
            changes = [c for c in changes if c.timestamp >= start_time]
        if end_time:
            changes = [c for c in changes if c.timestamp <= end_time]

        self._timeline = []
        for change in changes:
            self._timeline.append({
                "timestamp": change.timestamp.isoformat(),
                "rule_id": change.rule_id,
                "change_type": change.change_type,
                "department": change.department,
            })

        return self._timeline

    def get_statistics(self) -> Dict[str, Any]:
        """获取变更分析统计"""
        if not self._changes:
            return {
                "total_changes": 0,
                "unique_rules": 0,
                "unique_departments": 0,
            }

        rule_ids = set(c.rule_id for c in self._changes)
        departments = set(c.department for c in self._changes if c.department)

        stats = {
            "total_changes": len(self._changes),
            "unique_rules": len(rule_ids),
            "unique_departments": len(departments),
            "change_types": self.change_type_distribution().to_dict() if self._change_type_dist else {},
            "regressive_changes": len(self._regressive_changes),
            "aggressive_batches": len(self._aggressive_batches),
        }

        return stats

    def export_summary(self) -> Dict[str, Any]:
        """导出分析摘要"""
        return {
            "statistics": self.get_statistics(),
            "regressive_changes": [r.to_dict() for r in self._regressive_changes[:10]],
            "aggressive_batches": [b.to_dict() for b in self._aggressive_batches[:10]],
            "timeline": self._timeline[:100],  # 限制长度
        }