"""
Unit tests for TimeAligner
"""

import pytest
from datetime import datetime, timedelta
from qc_rule_drift.time_aligner import TimeAligner, AlignedRecord
from qc_rule_drift.audit_log_parser import AuditLogEntry, ChangeType, AuditLogParser
from qc_rule_drift.issue_tracker import IssueRecord, IssueSeverity, IssueTracker


class TestTimeAligner:
    """Test TimeAligner class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.aligner = TimeAligner(window_days=7)

    def test_align_basic(self):
        """Test basic time alignment"""
        # Parse audit log and issues
        audit_parser = AuditLogParser()
        audit_entries = audit_parser.parse("data/samples/sample_audit_log.csv")

        issue_tracker = IssueTracker()
        issue_records = issue_tracker.load("data/samples/sample_issues.csv")

        # Align
        aligned = self.aligner.align_by_time(audit_entries, issue_records)

        assert len(aligned) > 0
        assert all(isinstance(r, AlignedRecord) for r in aligned)

    def test_aligned_record_properties(self):
        """Test AlignedRecord properties"""
        audit_parser = AuditLogParser()
        audit_entries = audit_parser.parse("data/samples/sample_audit_log.csv")

        issue_tracker = IssueTracker()
        issue_records = issue_tracker.load("data/samples/sample_issues.csv")

        aligned = self.aligner.align_by_time(audit_entries, issue_records)

        for record in aligned:
            assert record.modification_id is not None
            assert record.audit_entry is not None
            assert record.window_days == 7
            assert record.issue_count >= 0

    def test_aligned_record_to_dict(self):
        """Test AlignedRecord.to_dict()"""
        audit_parser = AuditLogParser()
        audit_entries = audit_parser.parse("data/samples/sample_audit_log.csv")

        issue_tracker = IssueTracker()
        issue_records = issue_tracker.load("data/samples/sample_issues.csv")

        aligned = self.aligner.align_by_time(audit_entries, issue_records)

        if aligned:
            d = aligned[0].to_dict()
            assert "modification_id" in d
            assert "rule_id" in d
            assert "window_days" in d
            assert "issue_count" in d

    def test_sliding_window(self):
        """Test sliding window analysis"""
        audit_parser = AuditLogParser()
        audit_entries = audit_parser.parse("data/samples/sample_audit_log.csv")

        issue_tracker = IssueTracker()
        issue_records = issue_tracker.load("data/samples/sample_issues.csv")

        windows = self.aligner.sliding_window(
            audit_entries, issue_records, window_days=7, slide_days=1
        )

        assert len(windows) > 0
        for w in windows:
            assert "window_start" in w
            assert "window_end" in w
            assert "modification_count" in w
            assert "issue_count" in w

    def test_custom_window_days(self):
        """Test custom window days parameter"""
        audit_parser = AuditLogParser()
        audit_entries = audit_parser.parse("data/samples/sample_audit_log.csv")

        issue_tracker = IssueTracker()
        issue_records = issue_tracker.load("data/samples/sample_issues.csv")

        # Use 14 day window
        aligned = self.aligner.align_by_time(
            audit_entries, issue_records, window_days=14
        )

        assert all(r.window_days == 14 for r in aligned)

    def test_empty_data(self):
        """Test handling of empty data"""
        aligner = TimeAligner()
        aligned = aligner.align_by_time([], [])
        assert len(aligned) == 0

    def test_get_summary(self):
        """Test summary statistics"""
        audit_parser = AuditLogParser()
        audit_entries = audit_parser.parse("data/samples/sample_audit_log.csv")

        issue_tracker = IssueTracker()
        issue_records = issue_tracker.load("data/samples/sample_issues.csv")

        aligned = self.aligner.align_by_time(audit_entries, issue_records)

        summary = self.aligner.get_summary()
        assert "total_modifications" in summary
        assert "modifications_with_issues" in summary
        assert summary["total_modifications"] == len(aligned)

    def test_find_high_impact_modifications(self):
        """Test high impact modification detection"""
        audit_parser = AuditLogParser()
        audit_entries = audit_parser.parse("data/samples/sample_audit_log.csv")

        issue_tracker = IssueTracker()
        issue_records = issue_tracker.load("data/samples/sample_issues.csv")

        aligned = self.aligner.align_by_time(audit_entries, issue_records)

        high_impact = self.aligner.find_high_impact_modifications(aligned, min_issue_count=3)
        assert isinstance(high_impact, list)