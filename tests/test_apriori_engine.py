"""
Unit tests for AprioriEngine
"""

import pytest
from qc_rule_drift.apriori_engine import AprioriEngine, AssociationRule


class TestAprioriEngine:
    """Test AprioriEngine class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.engine = AprioriEngine(min_support=0.05, min_confidence=0.5, min_lift=1.0)

    def test_engine_initialization(self):
        """Test engine initialization"""
        assert self.engine.min_support == 0.05
        assert self.engine.min_confidence == 0.5
        assert self.engine.min_lift == 1.0

    def test_is_available(self):
        """Test mlxtend availability check"""
        available = self.engine.is_available()
        assert isinstance(available, bool)

    def test_build_transaction_matrix_from_lists(self):
        """Test building transaction matrix from list of lists"""
        transactions = [
            ["rule:rule_001", "change:modify", "dept:内科", "has_issues"],
            ["rule:rule_002", "change:add", "dept:外科"],
            ["rule:rule_001", "change:modify", "dept:内科", "has_issues", "issue_type:threshold_exceeded"],
        ]

        matrix = self.engine.build_transaction_matrix(transactions)
        assert matrix is not None
        assert len(matrix) == 3

    def test_mine_with_valid_data(self):
        """Test mining with valid transaction data"""
        transactions = [
            ["rule:rule_001", "change:modify", "dept:内科", "has_issues"],
            ["rule:rule_002", "change:add", "dept:外科", "has_issues"],
            ["rule:rule_001", "change:modify", "dept:内科", "has_issues"],
            ["rule:rule_003", "change:delete", "dept:急诊科"],
            ["rule:rule_001", "change:modify", "dept:内科"],
            ["rule:rule_002", "change:add", "dept:外科", "has_issues"],
            ["rule:rule_001", "change:modify", "dept:内科", "has_issues", "issue_type:threshold_exceeded"],
            ["rule:rule_004", "change:modify", "dept:内科"],
        ]

        self.engine.build_transaction_matrix(transactions)
        rules = self.engine.mine()

        # Rules may or may not be found depending on data characteristics
        assert isinstance(rules, list)

    def test_association_rule_to_dict(self):
        """Test AssociationRule.to_dict()"""
        rule = AssociationRule(
            antecedent=["rule:rule_001"],
            consequent=["has_issues"],
            support=0.5,
            confidence=0.7,
            lift=1.5,
        )

        d = rule.to_dict()
        assert "antecedent" in d
        assert "consequent" in d
        assert "support" in d
        assert "confidence" in d
        assert "lift" in d
        assert d["support"] == 0.5

    def test_association_rule_properties(self):
        """Test AssociationRule properties"""
        rule = AssociationRule(
            antecedent=["rule:rule_001", "change:modify"],
            consequent=["has_issues"],
            support=0.5,
            confidence=0.7,
            lift=1.5,
        )

        # Items are sorted alphabetically
        assert "rule:rule_001" in rule.antecedent_str
        assert "change:modify" in rule.antecedent_str
        assert " + " in rule.antecedent_str
        assert rule.consequent_str == "has_issues"

    def test_sort_rules(self):
        """Test rule sorting"""
        rules = [
            AssociationRule(["a"], ["b"], 0.5, 0.6, 1.2),
            AssociationRule(["c"], ["d"], 0.3, 0.8, 1.5),
            AssociationRule(["e"], ["f"], 0.4, 0.7, 1.0),
        ]

        self.engine._rules = rules
        sorted_rules = self.engine.sort_rules(by="lift")
        assert sorted_rules[0].lift >= sorted_rules[1].lift

    def test_get_top_rules(self):
        """Test getting top N rules"""
        rules = [
            AssociationRule(["a"], ["b"], 0.5, 0.6, 1.5),
            AssociationRule(["c"], ["d"], 0.3, 0.8, 1.2),
            AssociationRule(["e"], ["f"], 0.4, 0.7, 1.0),
        ]

        self.engine._rules = rules
        top = self.engine.get_top_rules(n=2)
        assert len(top) <= 2

    def test_get_issue_correlation_rules(self):
        """Test filtering issue correlation rules"""
        rules = [
            AssociationRule(["rule:rule_001"], ["has_issues"], 0.5, 0.7, 1.5),
            AssociationRule(["rule:rule_002"], ["no_issues"], 0.3, 0.5, 1.0),
            AssociationRule(["change:modify"], ["issue_type:threshold"], 0.4, 0.6, 1.3),
        ]

        self.engine._rules = rules
        issue_rules = self.engine.get_issue_correlation_rules()
        assert len(issue_rules) >= 1
        assert all(any("issue" in str(item) for item in r.consequent) for r in issue_rules)

    def test_get_statistics(self):
        """Test statistics generation"""
        rules = [
            AssociationRule(["a"], ["b"], 0.5, 0.7, 1.5),
            AssociationRule(["c"], ["d"], 0.3, 0.6, 1.2),
        ]
        self.engine._rules = rules

        stats = self.engine.get_statistics()
        assert "total_rules" in stats
        assert stats["total_rules"] == 2

    def test_export_rules_json(self):
        """Test JSON export"""
        rules = [
            AssociationRule(["rule:001"], ["has_issues"], 0.5, 0.7, 1.5),
        ]
        self.engine._rules = rules

        json_output = self.engine.export_rules_json()
        assert isinstance(json_output, list)
        assert len(json_output) == 1
        assert json_output[0]["antecedent"] == ["rule:001"]

    def test_empty_transaction_matrix(self):
        """Test error handling for empty matrix"""
        engine = AprioriEngine()
        with pytest.raises(ValueError):
            engine.build_transaction_matrix([])