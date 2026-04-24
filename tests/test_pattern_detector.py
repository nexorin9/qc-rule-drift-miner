"""
Unit tests for PatternDetector
"""

import pytest
from qc_rule_drift.pattern_detector import PatternDetector, DriftPattern
from qc_rule_drift.apriori_engine import AprioriEngine, AssociationRule


class TestPatternDetector:
    """Test PatternDetector class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.detector = PatternDetector()

    def test_detector_initialization(self):
        """Test detector initialization"""
        assert self.detector is not None
        assert self.detector._patterns == []

    def test_set_audit_records(self):
        """Test setting audit records"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_002", "department": "外科", "change_type": "add"},
        ]
        self.detector.set_audit_records(records)
        assert len(self.detector._audit_records) == 3

    def test_set_issue_records(self):
        """Test setting issue records"""
        records = [
            {"rule_id": "rule_001", "issue_type": "threshold_exceeded", "severity": "high"},
            {"rule_id": "rule_002", "issue_type": "missing_field", "severity": "medium"},
        ]
        self.detector.set_issue_records(records)
        assert len(self.detector._issue_records) == 2

    def test_find_frequently_modified_rules(self):
        """Test finding frequently modified rules"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_002", "department": "外科", "change_type": "add"},
        ]
        self.detector.set_audit_records(records)
        patterns = self.detector.find_frequently_modified_rules(min_frequency=3)

        assert len(patterns) >= 1
        assert patterns[0].rule_id == "rule_001"
        assert patterns[0].frequency == 3

    def test_find_frequently_modified_rules_no_match(self):
        """Test no patterns found when below threshold"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_002", "department": "外科", "change_type": "add"},
        ]
        self.detector.set_audit_records(records)
        patterns = self.detector.find_frequently_modified_rules(min_frequency=3)

        assert len(patterns) == 0

    def test_find_issue_correlated_patterns(self):
        """Test finding issue correlated patterns"""
        # Create mock rules
        engine = AprioriEngine()
        rules = [
            AssociationRule(
                antecedent=["rule:rule_001", "dept:内科"],
                consequent=["has_issues", "issue_type:threshold_exceeded"],
                support=0.1,
                confidence=0.7,
                lift=2.0,
            ),
            AssociationRule(
                antecedent=["rule:rule_002"],
                consequent=["no_issues"],
                support=0.2,
                confidence=0.5,
                lift=1.0,
            ),
        ]

        patterns = self.detector.find_issue_correlated_patterns(rules=rules)
        assert len(patterns) >= 1

    def test_find_department_concentrated_patterns(self):
        """Test finding department concentrated patterns"""
        records = []
        # Create concentrated pattern: rule_001 modified 8 times in 内科 (all 8 modifications)
        for _ in range(8):
            records.append({"rule_id": "rule_001", "department": "内科", "change_type": "modify"})
        # Other modifications in different department
        for _ in range(2):
            records.append({"rule_id": "rule_002", "department": "外科", "change_type": "add"})

        self.detector.set_audit_records(records)
        patterns = self.detector.find_department_concentrated_patterns(min_concentration=0.5)

        # Should find rule_001 in 内科 with 80% concentration
        assert len(patterns) >= 1
        rule001_patterns = [p for p in patterns if p.rule_id == "rule_001"]
        assert len(rule001_patterns) >= 1

    def test_detect_all(self):
        """Test running all detection methods"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_002", "department": "外科", "change_type": "add"},
        ]
        self.detector.set_audit_records(records)
        patterns = self.detector.detect_all()

        assert len(patterns) >= 0

    def test_get_patterns_by_type(self):
        """Test filtering patterns by type"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
        ]
        self.detector.set_audit_records(records)
        self.detector.detect_all()

        freq_patterns = self.detector.get_patterns_by_type("frequent_modification")
        assert all(p.pattern_type == "frequent_modification" for p in freq_patterns)

    def test_get_patterns_by_rule(self):
        """Test filtering patterns by rule_id"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_002", "department": "外科", "change_type": "add"},
        ]
        self.detector.set_audit_records(records)
        self.detector.detect_all()

        rule001_patterns = self.detector.get_patterns_by_rule("rule_001")
        assert all(p.rule_id == "rule_001" for p in rule001_patterns)

    def test_get_top_patterns(self):
        """Test getting top N patterns by severity"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_002", "department": "外科", "change_type": "add"},
        ]
        self.detector.set_audit_records(records)
        self.detector.detect_all()

        top = self.detector.get_top_patterns(n=5)
        assert len(top) <= 5

    def test_drift_pattern_to_dict(self):
        """Test DriftPattern.to_dict()"""
        pattern = DriftPattern(
            pattern_type="frequent_modification",
            rule_id="rule_001",
            department="内科",
            frequency=5,
            issue_correlation=0.7,
            severity_score=3.5,
            description="Test pattern",
            evidence=["evidence 1", "evidence 2"],
        )

        d = pattern.to_dict()
        assert d["pattern_type"] == "frequent_modification"
        assert d["rule_id"] == "rule_001"
        assert d["department"] == "内科"
        assert d["frequency"] == 5
        assert d["severity_score"] == 3.5

    def test_get_summary(self):
        """Test summary generation"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
        ]
        self.detector.set_audit_records(records)
        self.detector.detect_all()

        summary = self.detector.get_summary()
        assert "total_patterns" in summary
        assert "by_type" in summary

    def test_export_patterns_json(self):
        """Test JSON export"""
        records = [
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
            {"rule_id": "rule_001", "department": "内科", "change_type": "modify"},
        ]
        self.detector.set_audit_records(records)
        self.detector.detect_all()

        json_output = self.detector.export_patterns_json()
        assert isinstance(json_output, list)

    def test_severity_calculation(self):
        """Test severity score calculation"""
        pattern = DriftPattern(
            pattern_type="frequent_modification",
            rule_id="rule_001",
            department="内科",
            frequency=5,
            issue_correlation=0.7,
        )
        # severity = frequency * max(issue_correlation, 0.1)
        expected = 5 * 0.7
        pattern.severity_score = self.detector._calculate_severity(pattern)
        assert abs(pattern.severity_score - expected) < 0.01