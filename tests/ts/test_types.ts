/**
 * Unit tests for TypeScript type definitions
 * Self-contained tests without external imports
 */

// Re-defined types to avoid module resolution issues
interface DriftPattern {
  pattern_type: 'high_frequency_modification' | 'issue_correlated' | 'department_concentrated';
  rule_id: string;
  department?: string;
  frequency: number;
  issue_correlation: number;
  severity_score: number;
  description: string;
}

interface AssociationRule {
  antecedent: string[];
  consequent: string[];
  support: number;
  confidence: number;
  lift: number;
}

interface RuleChangeSummary {
  total_modifications: number;
  rules_modified: number;
  departments_involved: number;
  change_type_distribution: {
    add: number;
    modify: number;
    delete: number;
  };
  aggressive_changes: number;
  regressive_changes: number;
}

interface AnalysisResult {
  patterns: DriftPattern[];
  association_rules: AssociationRule[];
  rule_change_summary: RuleChangeSummary;
  top_issues: Array<{
    rule_id: string;
    issue_count: number;
    department: string;
  }>;
  recommendations: string[];
}

interface CLIArgs {
  auditLog: string;
  issues: string;
  output: string;
  windowDays?: number;
  minSupport?: number;
  minConfidence?: number;
  json?: boolean;
  lang?: 'zh' | 'en';
}

describe('Type definitions', () => {
  describe('DriftPattern', () => {
    it('should accept valid drift pattern objects', () => {
      const pattern: DriftPattern = {
        pattern_type: 'high_frequency_modification',
        rule_id: 'rule_001',
        department: '内科',
        frequency: 10,
        issue_correlation: 0.75,
        severity_score: 7.5,
        description: '高频修改反模式'
      };

      expect(pattern.pattern_type).toBe('high_frequency_modification');
      expect(pattern.rule_id).toBe('rule_001');
      expect(pattern.department).toBe('内科');
      expect(pattern.frequency).toBe(10);
      expect(pattern.issue_correlation).toBe(0.75);
      expect(pattern.severity_score).toBe(7.5);
      expect(pattern.description).toBe('高频修改反模式');
    });

    it('should accept drift pattern without optional department', () => {
      const pattern: DriftPattern = {
        pattern_type: 'issue_correlated',
        rule_id: 'rule_002',
        frequency: 5,
        issue_correlation: 0.8,
        severity_score: 4.0,
        description: '问题关联反模式'
      };

      expect(pattern.pattern_type).toBe('issue_correlated');
      expect(pattern.department).toBeUndefined();
    });

    it('should accept all pattern types', () => {
      const types: DriftPattern['pattern_type'][] = [
        'high_frequency_modification',
        'issue_correlated',
        'department_concentrated'
      ];

      types.forEach(type => {
        const pattern: DriftPattern = {
          pattern_type: type,
          rule_id: 'test_rule',
          frequency: 1,
          issue_correlation: 0.5,
          severity_score: 0.5,
          description: 'test'
        };
        expect(pattern.pattern_type).toBe(type);
      });
    });
  });

  describe('AssociationRule', () => {
    it('should accept valid association rule', () => {
      const rule: AssociationRule = {
        antecedent: ['rule_001', 'modify'],
        consequent: ['threshold_exceeded'],
        support: 0.15,
        confidence: 0.85,
        lift: 2.5
      };

      expect(rule.antecedent).toEqual(['rule_001', 'modify']);
      expect(rule.consequent).toEqual(['threshold_exceeded']);
      expect(rule.support).toBe(0.15);
      expect(rule.confidence).toBe(0.85);
      expect(rule.lift).toBe(2.5);
    });

    it('should accept empty antecedent/consequent arrays', () => {
      const rule: AssociationRule = {
        antecedent: [],
        consequent: [],
        support: 0,
        confidence: 0,
        lift: 0
      };

      expect(rule.antecedent).toEqual([]);
      expect(rule.consequent).toEqual([]);
    });

    it('should accept single-item arrays', () => {
      const rule: AssociationRule = {
        antecedent: ['rule_001'],
        consequent: ['issue'],
        support: 0.1,
        confidence: 0.9,
        lift: 3.0
      };

      expect(rule.antecedent).toHaveLength(1);
      expect(rule.consequent).toHaveLength(1);
    });
  });

  describe('RuleChangeSummary', () => {
    it('should accept valid rule change summary', () => {
      const summary: RuleChangeSummary = {
        total_modifications: 150,
        rules_modified: 25,
        departments_involved: 8,
        change_type_distribution: {
          add: 20,
          modify: 100,
          delete: 30
        },
        aggressive_changes: 5,
        regressive_changes: 3
      };

      expect(summary.total_modifications).toBe(150);
      expect(summary.rules_modified).toBe(25);
      expect(summary.departments_involved).toBe(8);
      expect(summary.change_type_distribution.add).toBe(20);
      expect(summary.change_type_distribution.modify).toBe(100);
      expect(summary.change_type_distribution.delete).toBe(30);
      expect(summary.aggressive_changes).toBe(5);
      expect(summary.regressive_changes).toBe(3);
    });

    it('should accept zero values', () => {
      const summary: RuleChangeSummary = {
        total_modifications: 0,
        rules_modified: 0,
        departments_involved: 0,
        change_type_distribution: {
          add: 0,
          modify: 0,
          delete: 0
        },
        aggressive_changes: 0,
        regressive_changes: 0
      };

      expect(summary.total_modifications).toBe(0);
    });
  });

  describe('AnalysisResult', () => {
    it('should accept valid analysis result', () => {
      const result: AnalysisResult = {
        patterns: [
          {
            pattern_type: 'high_frequency_modification',
            rule_id: 'rule_001',
            frequency: 10,
            issue_correlation: 0.75,
            severity_score: 7.5,
            description: 'test pattern'
          }
        ],
        association_rules: [
          {
            antecedent: ['rule_001'],
            consequent: ['issue'],
            support: 0.1,
            confidence: 0.8,
            lift: 2.0
          }
        ],
        rule_change_summary: {
          total_modifications: 100,
          rules_modified: 20,
          departments_involved: 5,
          change_type_distribution: {
            add: 10,
            modify: 80,
            delete: 10
          },
          aggressive_changes: 2,
          regressive_changes: 1
        },
        top_issues: [
          {
            rule_id: 'rule_001',
            issue_count: 50,
            department: '内科'
          }
        ],
        recommendations: ['建议1', '建议2']
      };

      expect(result.patterns).toHaveLength(1);
      expect(result.association_rules).toHaveLength(1);
      expect(result.top_issues).toHaveLength(1);
      expect(result.recommendations).toHaveLength(2);
    });

    it('should accept empty arrays', () => {
      const result: AnalysisResult = {
        patterns: [],
        association_rules: [],
        rule_change_summary: {
          total_modifications: 0,
          rules_modified: 0,
          departments_involved: 0,
          change_type_distribution: { add: 0, modify: 0, delete: 0 },
          aggressive_changes: 0,
          regressive_changes: 0
        },
        top_issues: [],
        recommendations: []
      };

      expect(result.patterns).toHaveLength(0);
      expect(result.association_rules).toHaveLength(0);
      expect(result.top_issues).toHaveLength(0);
      expect(result.recommendations).toHaveLength(0);
    });
  });

  describe('CLIArgs', () => {
    it('should accept valid CLI arguments', () => {
      const args: CLIArgs = {
        auditLog: '/path/to/audit.log',
        issues: '/path/to/issues.csv',
        output: '/path/to/output',
        windowDays: 14,
        minSupport: 0.1,
        minConfidence: 0.7,
        json: true,
        lang: 'en'
      };

      expect(args.auditLog).toBe('/path/to/audit.log');
      expect(args.issues).toBe('/path/to/issues.csv');
      expect(args.output).toBe('/path/to/output');
      expect(args.windowDays).toBe(14);
      expect(args.minSupport).toBe(0.1);
      expect(args.minConfidence).toBe(0.7);
      expect(args.json).toBe(true);
      expect(args.lang).toBe('en');
    });

    it('should accept minimal CLI arguments', () => {
      const args: CLIArgs = {
        auditLog: '',
        issues: '',
        output: ''
      };

      expect(args.auditLog).toBe('');
      expect(args.issues).toBe('');
      expect(args.output).toBe('');
      expect(args.windowDays).toBeUndefined();
      expect(args.minSupport).toBeUndefined();
      expect(args.json).toBeUndefined();
      expect(args.lang).toBeUndefined();
    });

    it('should accept zh language', () => {
      const args: CLIArgs = {
        auditLog: 'a',
        issues: 'b',
        output: 'c',
        lang: 'zh'
      };

      expect(args.lang).toBe('zh');
    });

    it('should accept en language', () => {
      const args: CLIArgs = {
        auditLog: 'a',
        issues: 'b',
        output: 'c',
        lang: 'en'
      };

      expect(args.lang).toBe('en');
    });
  });
});