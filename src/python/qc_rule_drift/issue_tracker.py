"""
质控问题记录读取器
支持 CSV/JSON/SQLite 格式的质控问题记录读取
"""

import csv
import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any


class IssueSeverity(Enum):
    """问题严重程度枚举"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    UNKNOWN = "unknown"

    @classmethod
    def from_string(cls, value: str) -> "IssueSeverity":
        """从字符串转换为枚举"""
        value_lower = value.lower().strip()
        mapping = {
            "low": cls.LOW,
            "l": cls.LOW,
            "minor": cls.LOW,
            "medium": cls.MEDIUM,
            "med": cls.MEDIUM,
            "m": cls.MEDIUM,
            "moderate": cls.MEDIUM,
            "high": cls.HIGH,
            "h": cls.HIGH,
            "major": cls.HIGH,
            "critical": cls.CRITICAL,
            "c": cls.CRITICAL,
            "fatal": cls.CRITICAL,
            "blocker": cls.CRITICAL,
        }
        return mapping.get(value_lower, cls.UNKNOWN)

    def to_score(self) -> int:
        """转换为数值分数（用于计算）"""
        mapping = {
            self.LOW: 1,
            self.MEDIUM: 2,
            self.HIGH: 3,
            self.CRITICAL: 4,
            self.UNKNOWN: 0,
        }
        return mapping.get(self, 0)


@dataclass
class IssueRecord:
    """质控问题记录"""

    issue_id: str
    timestamp: datetime
    rule_id: str
    department: Optional[str] = None
    issue_type: Optional[str] = None
    severity: IssueSeverity = IssueSeverity.UNKNOWN
    description: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "issue_id": self.issue_id,
            "timestamp": self.timestamp.isoformat(),
            "rule_id": self.rule_id,
            "department": self.department,
            "issue_type": self.issue_type,
            "severity": self.severity.value,
            "description": self.description,
            "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IssueRecord":
        """从字典创建"""
        timestamp = data.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        severity = data.get("severity", "unknown")
        if isinstance(severity, str):
            severity = IssueSeverity.from_string(severity)

        return cls(
            issue_id=data.get("issue_id", ""),
            timestamp=timestamp,
            rule_id=data.get("rule_id", ""),
            department=data.get("department"),
            issue_type=data.get("issue_type"),
            severity=severity,
            description=data.get("description"),
            extra=data.get("extra", {}),
        )


class IssueTracker:
    """质控问题记录读取器"""

    def __init__(self, date_format: str = "%Y-%m-%d %H:%M:%S"):
        self.date_format = date_format
        self.records: List[IssueRecord] = []
        self._parse_errors: List[str] = []

    def load(self, file_path: str) -> List[IssueRecord]:
        """根据文件扩展名自动选择加载方法"""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".csv":
            return self.load_csv(file_path)
        elif suffix == ".json":
            return self.load_json(file_path)
        elif suffix == ".db" or suffix == ".sqlite" or suffix == ".sqlite3":
            return self.load_sqlite(file_path)
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

    def load_csv(self, file_path: str, encoding: str = "utf-8") -> List[IssueRecord]:
        """从 CSV 文件加载"""
        self.records = []
        self._parse_errors = []

        try:
            with open(file_path, "r", encoding=encoding) as f:
                sample = f.read(1024)
                f.seek(0)
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
                reader = csv.DictReader(f, dialect=dialect)

                for row_num, row in enumerate(reader, start=2):
                    try:
                        record = self._parse_row(row)
                        if record:
                            self.records.append(record)
                    except Exception as e:
                        self._parse_errors.append(f"Row {row_num}: {str(e)}")

        except Exception as e:
            raise RuntimeError(f"Failed to parse CSV file {file_path}: {str(e)}")

        return self.records

    def load_json(self, file_path: str) -> List[IssueRecord]:
        """从 JSON 文件加载"""
        self.records = []
        self._parse_errors = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                items = data.get("issues", data.get("records", data.get("data", [])))
            else:
                items = []

            for idx, item in enumerate(items):
                try:
                    record = IssueRecord.from_dict(item)
                    self.records.append(record)
                except Exception as e:
                    self._parse_errors.append(f"Item {idx}: {str(e)}")

        except Exception as e:
            raise RuntimeError(f"Failed to parse JSON file {file_path}: {str(e)}")

        return self.records

    def load_sqlite(self, file_path: str, query: str = "SELECT * FROM issues") -> List[IssueRecord]:
        """从 SQLite 数据库加载"""
        self.records = []
        self._parse_errors = []

        try:
            conn = sqlite3.connect(file_path)
            cursor = conn.cursor()
            cursor.execute(query)

            for row_num, row in enumerate(cursor.fetchall(), start=1):
                try:
                    # 假设列顺序: issue_id, timestamp, rule_id, department, issue_type, severity, description
                    columns = [desc[0] for desc in cursor.description]
                    row_dict = dict(zip(columns, row))
                    record = self._parse_row(row_dict)
                    if record:
                        self.records.append(record)
                except Exception as e:
                    self._parse_errors.append(f"Row {row_num}: {str(e)}")

            conn.close()

        except Exception as e:
            raise RuntimeError(f"Failed to parse SQLite file {file_path}: {str(e)}")

        return self.records

    def _parse_row(self, row: Dict[str, Any]) -> Optional[IssueRecord]:
        """解析单行数据"""
        if not row:
            return None

        # 标准化字段名
        normalized_row = {}
        for key, value in row.items():
            if key is None:
                continue
            norm_key = str(key).strip().lower().replace(" ", "_")
            normalized_row[norm_key] = value

        # 解析时间戳
        timestamp = normalized_row.get("timestamp") or normalized_row.get("time") or normalized_row.get("datetime")
        if isinstance(timestamp, str):
            timestamp = self._parse_timestamp(timestamp)
        elif not isinstance(timestamp, datetime):
            timestamp = datetime.now()

        # 解析严重程度
        severity_str = normalized_row.get("severity")
        if isinstance(severity_str, str):
            severity = IssueSeverity.from_string(severity_str)
        else:
            severity = IssueSeverity.UNKNOWN

        # 提取必填字段
        rule_id = normalized_row.get("rule_id") or normalized_row.get("ruleid") or normalized_row.get("rule")
        issue_id = normalized_row.get("issue_id") or normalized_row.get("issueid") or normalized_row.get("id")

        if not rule_id:
            raise ValueError("Missing rule_id")

        return IssueRecord(
            issue_id=str(issue_id or ""),
            timestamp=timestamp,
            rule_id=str(rule_id),
            department=normalized_row.get("department") or normalized_row.get("dept"),
            issue_type=normalized_row.get("issue_type") or normalized_row.get("issuetype"),
            severity=severity,
            description=normalized_row.get("description") or normalized_row.get("desc"),
        )

    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """解析时间戳字符串"""
        timestamp_str = timestamp_str.strip()

        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S.%f",
            "%Y-%m-%d",
            "%Y/%m/%d",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(timestamp_str, fmt)
            except ValueError:
                continue

        try:
            return datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        except ValueError:
            pass

        raise ValueError(f"Unable to parse timestamp: {timestamp_str}")

    def get_issues_in_window(
        self,
        anchor_time: datetime,
        window_days: int = 7,
        rule_id: Optional[str] = None
    ) -> List[IssueRecord]:
        """获取时间窗口内的问题记录"""
        from datetime import timedelta

        start_time = anchor_time
        end_time = anchor_time + timedelta(days=window_days)

        filtered = [
            r for r in self.records
            if start_time <= r.timestamp <= end_time
        ]

        if rule_id:
            filtered = [r for r in filtered if r.rule_id == rule_id]

        return filtered

    def get_issues_by_rule_id(self, rule_id: str) -> List[IssueRecord]:
        """按规则ID获取所有问题"""
        return [r for r in self.records if r.rule_id == rule_id]

    def get_issues_by_department(self, department: str) -> List[IssueRecord]:
        """按部门获取所有问题"""
        return [r for r in self.records if r.department == department]

    def get_issues_by_type(self, issue_type: str) -> List[IssueRecord]:
        """按问题类型获取所有问题"""
        return [r for r in self.records if r.issue_type == issue_type]

    def aggregate_by_rule(self) -> Dict[str, int]:
        """按规则ID聚合问题数量"""
        result: Dict[str, int] = {}
        for record in self.records:
            result[record.rule_id] = result.get(record.rule_id, 0) + 1
        return result

    def aggregate_by_department(self) -> Dict[str, int]:
        """按部门聚合问题数量"""
        result: Dict[str, int] = {}
        for record in self.records:
            if record.department:
                result[record.department] = result.get(record.department, 0) + 1
        return result

    def aggregate_by_type(self) -> Dict[str, int]:
        """按问题类型聚合问题数量"""
        result: Dict[str, int] = {}
        for record in self.records:
            if record.issue_type:
                result[record.issue_type] = result.get(record.issue_type, 0) + 1
        return result

    def aggregate_by_severity(self) -> Dict[str, int]:
        """按严重程度聚合问题数量"""
        result: Dict[str, int] = {}
        for record in self.records:
            severity_value = record.severity.value
            result[severity_value] = result.get(severity_value, 0) + 1
        return result

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "total_records": len(self.records),
            "parse_errors": len(self._parse_errors),
            "by_severity": self.aggregate_by_severity(),
            "by_type": self.aggregate_by_type(),
            "by_department": self.aggregate_by_department(),
            "by_rule": self.aggregate_by_rule(),
            "departments": list(set(r.department for r in self.records if r.department)),
            "issue_types": list(set(r.issue_type for r in self.records if r.issue_type)),
            "rules": list(set(r.rule_id for r in self.records)),
        }
