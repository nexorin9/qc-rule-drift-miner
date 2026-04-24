"""
Unit tests for AuditLogParser
"""

import pytest
from datetime import datetime
from qc_rule_drift.audit_log_parser import AuditLogParser, AuditLogEntry, ChangeType


class TestAuditLogParser:
    """Test AuditLogParser class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.parser = AuditLogParser()

    def test_parse_csv_basic(self):
        """Test basic CSV parsing"""
        parser = AuditLogParser()
        entries = parser.parse("data/samples/sample_audit_log.csv")

        assert len(entries) > 0
        assert all(isinstance(e, AuditLogEntry) for e in entries)

    def test_entry_properties(self):
        """Test AuditLogEntry properties"""
        parser = AuditLogParser()
        entries = parser.parse("data/samples/sample_audit_log.csv")

        for entry in entries:
            assert entry.operator_id is not None
            assert entry.timestamp is not None
            assert entry.rule_id is not None
            assert isinstance(entry.change_type, ChangeType)

    def test_change_type_enum(self):
        """Test ChangeType enum values"""
        assert ChangeType.ADD.value == "add"
        assert ChangeType.MODIFY.value == "modify"
        assert ChangeType.DELETE.value == "delete"

    def test_change_type_from_string(self):
        """Test ChangeType.from_string()"""
        assert ChangeType.from_string("add") == ChangeType.ADD
        assert ChangeType.from_string("modify") == ChangeType.MODIFY
        assert ChangeType.from_string("delete") == ChangeType.DELETE
        assert ChangeType.from_string("new") == ChangeType.ADD
        assert ChangeType.from_string("unknown_type") == ChangeType.UNKNOWN

    def test_entry_to_dict(self):
        """Test AuditLogEntry.to_dict()"""
        entry = AuditLogEntry(
            operator_id="op001",
            timestamp=datetime(2026, 1, 1, 0, 0, 0),
            rule_id="rule_001",
            change_type=ChangeType.ADD,
            department="内科",
        )

        d = entry.to_dict()
        assert d["operator_id"] == "op001"
        assert d["rule_id"] == "rule_001"
        assert d["change_type"] == "add"
        assert d["department"] == "内科"

    def test_entry_from_dict(self):
        """Test AuditLogEntry.from_dict()"""
        data = {
            "operator_id": "op002",
            "timestamp": "2026-01-01 00:00:00",
            "rule_id": "rule_002",
            "change_type": "modify",
            "department": "外科",
        }

        entry = AuditLogEntry.from_dict(data)
        assert entry.operator_id == "op002"
        assert entry.rule_id == "rule_002"
        assert entry.change_type == ChangeType.MODIFY
        assert entry.department == "外科"

    def test_filter_by_department(self):
        """Test department filtering"""
        parser = AuditLogParser()
        entries = parser.parse("data/samples/sample_audit_log.csv")

        dept_entries = parser.filter_by_department("内科")
        assert all(e.department == "内科" for e in dept_entries)

    def test_filter_by_rule_id(self):
        """Test rule_id filtering"""
        parser = AuditLogParser()
        entries = parser.parse("data/samples/sample_audit_log.csv")

        rule_entries = parser.filter_by_rule_id("rule_001")
        assert all(e.rule_id == "rule_001" for e in rule_entries)

    def test_filter_by_change_type(self):
        """Test change_type filtering"""
        parser = AuditLogParser()
        entries = parser.parse("data/samples/sample_audit_log.csv")

        add_entries = parser.filter_by_change_type(ChangeType.ADD)
        assert all(e.change_type == ChangeType.ADD for e in add_entries)

    def test_get_statistics(self):
        """Test statistics generation"""
        parser = AuditLogParser()
        parser.parse("data/samples/sample_audit_log.csv")

        stats = parser.get_statistics()
        assert "total_entries" in stats
        assert "by_change_type" in stats
        assert stats["total_entries"] > 0