"""
审计日志解析器
支持 CSV/JSON/Excel 格式的质控系统审计日志读取
"""

import csv
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any, Union

# 获取 logger
logger = logging.getLogger("qc_rule_drift")


class ChangeType(Enum):
    """规则变更类型枚举"""
    ADD = "add"
    MODIFY = "modify"
    DELETE = "delete"
    UNKNOWN = "unknown"

    @classmethod
    def from_string(cls, value: str) -> "ChangeType":
        """从字符串转换为枚举"""
        value_lower = value.lower().strip()
        mapping = {
            "add": cls.ADD,
            "new": cls.ADD,
            "create": cls.ADD,
            "added": cls.ADD,
            "modify": cls.MODIFY,
            "update": cls.MODIFY,
            "edit": cls.MODIFY,
            "modified": cls.MODIFY,
            "changed": cls.MODIFY,
            "delete": cls.DELETE,
            "remove": cls.DELETE,
            "deleted": cls.DELETE,
        }
        return mapping.get(value_lower, cls.UNKNOWN)


@dataclass
class AuditLogEntry:
    """审计日志条目"""

    operator_id: str
    timestamp: datetime
    rule_id: str
    change_type: ChangeType
    before_state: Optional[str] = None
    after_state: Optional[str] = None
    department: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "operator_id": self.operator_id,
            "timestamp": self.timestamp.isoformat(),
            "rule_id": self.rule_id,
            "change_type": self.change_type.value,
            "before_state": self.before_state,
            "after_state": self.after_state,
            "department": self.department,
            "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditLogEntry":
        """从字典创建"""
        timestamp = data.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        change_type = data.get("change_type", "unknown")
        if isinstance(change_type, str):
            change_type = ChangeType.from_string(change_type)

        return cls(
            operator_id=data.get("operator_id", ""),
            timestamp=timestamp,
            rule_id=data.get("rule_id", ""),
            change_type=change_type,
            before_state=data.get("before_state"),
            after_state=data.get("after_state"),
            department=data.get("department"),
            extra=data.get("extra", {}),
        )


class AuditLogParser:
    """审计日志解析器"""

    def __init__(self, date_format: str = "%Y-%m-%d %H:%M:%S"):
        self.date_format = date_format
        self.entries: List[AuditLogEntry] = []
        self._parse_errors: List[str] = []

    def parse(self, file_path: str) -> List[AuditLogEntry]:
        """根据文件扩展名自动选择解析方法"""
        logger.debug(f"开始解析审计日志: {file_path}")
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".csv":
            result = self.parse_csv(file_path)
        elif suffix == ".json":
            result = self.parse_json(file_path)
        elif suffix in [".xlsx", ".xls"]:
            result = self.parse_excel(file_path)
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

        logger.info(f"审计日志解析完成，共 {len(result)} 条记录")
        return result

    def parse_csv(self, file_path: str, encoding: str = "utf-8") -> List[AuditLogEntry]:
        """解析 CSV 格式审计日志"""
        self.entries = []
        self._parse_errors = []

        try:
            with open(file_path, "r", encoding=encoding) as f:
                # 尝试检测分隔符
                sample = f.read(1024)
                f.seek(0)
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
                reader = csv.DictReader(f, dialect=dialect)

                for row_num, row in enumerate(reader, start=2):
                    try:
                        entry = self._parse_row(row)
                        if entry:
                            self.entries.append(entry)
                    except Exception as e:
                        self._parse_errors.append(f"Row {row_num}: {str(e)}")

        except Exception as e:
            logger.error(f"CSV 解析失败: {file_path}, 错误: {str(e)}")
            raise RuntimeError(f"Failed to parse CSV file {file_path}: {str(e)}")

        logger.info(f"CSV 解析完成，共 {len(self.entries)} 条记录")
        return self.entries

    def parse_json(self, file_path: str) -> List[AuditLogEntry]:
        """解析 JSON 格式审计日志"""
        self.entries = []
        self._parse_errors = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # 支持多种 JSON 格式
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                # 可能嵌套在某个键下
                items = data.get("logs", data.get("entries", data.get("data", [])))
            else:
                items = []

            for idx, item in enumerate(items):
                try:
                    entry = AuditLogEntry.from_dict(item)
                    self._validate_entry(entry)
                    self.entries.append(entry)
                except Exception as e:
                    self._parse_errors.append(f"Item {idx}: {str(e)}")

        except Exception as e:
            raise RuntimeError(f"Failed to parse JSON file {file_path}: {str(e)}")

        return self.entries

    def parse_excel(self, file_path: str) -> List[AuditLogEntry]:
        """解析 Excel 格式审计日志"""
        self.entries = []
        self._parse_errors = []

        try:
            import openpyxl
        except ImportError:
            raise ImportError("openpyxl is required for Excel parsing. Install with: pip install openpyxl")

        try:
            wb = openpyxl.load_workbook(file_path, read_only=True)
            ws = wb.active

            # 获取表头
            headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
            header_map = self._build_header_map(headers)

            for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                try:
                    row_dict = {headers[i]: row[i] for i in range(len(headers))}
                    entry = self._parse_row(row_dict)
                    if entry:
                        self.entries.append(entry)
                except Exception as e:
                    self._parse_errors.append(f"Row {row_num}: {str(e)}")

            wb.close()

        except Exception as e:
            raise RuntimeError(f"Failed to parse Excel file {file_path}: {str(e)}")

        return self.entries

    def _build_header_map(self, headers: List) -> Dict[str, int]:
        """构建表头映射（字段名到列索引）"""
        header_map = {}
        normalized_headers = []

        for h in headers:
            if h is None:
                continue
            # 标准化字段名
            norm_h = str(h).strip().lower().replace(" ", "_")
            header_map[norm_h] = len(normalized_headers)
            normalized_headers.append(h)

        return header_map

    def _parse_row(self, row: Dict[str, Any]) -> Optional[AuditLogEntry]:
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

        # 解析变更类型
        change_type_str = normalized_row.get("change_type") or normalized_row.get("operation") or normalized_row.get("action")
        if isinstance(change_type_str, str):
            change_type = ChangeType.from_string(change_type_str)
        else:
            change_type = ChangeType.UNKNOWN

        # 提取必填字段
        rule_id = normalized_row.get("rule_id") or normalized_row.get("ruleid") or normalized_row.get("rule")
        operator_id = normalized_row.get("operator_id") or normalized_row.get("operatorid") or normalized_row.get("operator") or normalized_row.get("user")

        if not rule_id:
            raise ValueError("Missing rule_id")

        return AuditLogEntry(
            operator_id=str(operator_id or ""),
            timestamp=timestamp,
            rule_id=str(rule_id),
            change_type=change_type,
            before_state=normalized_row.get("before_state") or normalized_row.get("before"),
            after_state=normalized_row.get("after_state") or normalized_row.get("after"),
            department=normalized_row.get("department") or normalized_row.get("dept"),
        )

    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """解析时间戳字符串"""
        timestamp_str = timestamp_str.strip()

        # 尝试多种格式
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S.%f",
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%d/%m/%Y %H:%M:%S",
            "%m/%d/%Y %H:%M:%S",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(timestamp_str, fmt)
            except ValueError:
                continue

        # 尝试 ISO 格式
        try:
            return datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        except ValueError:
            pass

        raise ValueError(f"Unable to parse timestamp: {timestamp_str}")

    def _validate_entry(self, entry: AuditLogEntry) -> None:
        """验证条目必填字段"""
        if not entry.rule_id:
            raise ValueError("Missing rule_id")

    def get_entries(self) -> List[AuditLogEntry]:
        """获取所有解析的条目"""
        return self.entries

    def get_parse_errors(self) -> List[str]:
        """获取解析错误列表"""
        return self._parse_errors

    def filter_by_department(self, department: str) -> List[AuditLogEntry]:
        """按部门筛选"""
        return [e for e in self.entries if e.department == department]

    def filter_by_rule_id(self, rule_id: str) -> List[AuditLogEntry]:
        """按规则ID筛选"""
        return [e for e in self.entries if e.rule_id == rule_id]

    def filter_by_change_type(self, change_type: ChangeType) -> List[AuditLogEntry]:
        """按变更类型筛选"""
        return [e for e in self.entries if e.change_type == change_type]

    def filter_by_timerange(self, start: datetime, end: datetime) -> List[AuditLogEntry]:
        """按时间范围筛选"""
        return [e for e in self.entries if start <= e.timestamp <= end]

    def get_statistics(self) -> Dict[str, Any]:
        """获取解析统计信息"""
        return {
            "total_entries": len(self.entries),
            "parse_errors": len(self._parse_errors),
            "by_change_type": {
                ct.value: len([e for e in self.entries if e.change_type == ct])
                for ct in ChangeType
            },
            "departments": list(set(e.department for e in self.entries if e.department)),
            "rules": list(set(e.rule_id for e in self.entries)),
            "operators": list(set(e.operator_id for e in self.entries if e.operator_id)),
        }
