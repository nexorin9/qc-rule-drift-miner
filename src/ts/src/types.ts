/**
 * Type definitions for qc-rule-drift-miner
 * Interfaces for interacting with Python analysis results
 */

export interface DriftPattern {
  pattern_type: 'high_frequency_modification' | 'issue_correlated' | 'department_concentrated';
  rule_id: string;
  department?: string;
  frequency: number;
  issue_correlation: number;
  severity_score: number;
  description: string;
}

export interface AssociationRule {
  antecedent: string[];
  consequent: string[];
  support: number;
  confidence: number;
  lift: number;
}

export interface RuleChangeSummary {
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

export interface AnalysisResult {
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

export interface InteractiveAnswers {
  department?: string;
  ruleType?: string;
  timeRange?: string;
  topN?: number;
  exportFormat?: 'json' | 'html' | 'pdf' | 'excel' | 'both';
}

export interface CLIArgs {
  auditLog: string;
  issues: string;
  output: string;
  windowDays?: number;
  minSupport?: number;
  minConfidence?: number;
  format?: 'text' | 'json' | 'html' | 'pdf' | 'excel' | 'all';
  json?: boolean;
  lang?: 'zh' | 'en';
  interactive?: boolean;
}

/**
 * Re-export drift pattern types for external use
 */
export type { DriftPattern as DriftPatternDTO };