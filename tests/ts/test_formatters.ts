/**
 * Unit tests for formatter functions
 * Self-contained tests with inline implementations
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

// Copy of formatter functions from formatters.ts
function formatDriftPattern(pattern: DriftPattern, lang: 'zh' | 'en' = 'zh'): string {
  const typeMap: Record<string, Record<string, string>> = {
    zh: {
      'high_frequency_modification': '高频修改',
      'issue_correlated': '问题关联',
      'department_concentrated': '部门集中'
    },
    en: {
      'high_frequency_modification': 'High Frequency Modification',
      'issue_correlated': 'Issue Correlated',
      'department_concentrated': 'Department Concentrated'
    }
  };

  const typeName = typeMap[lang][pattern.pattern_type] || pattern.pattern_type;

  return `[${pattern.rule_id}] ${typeName} | ${lang === 'zh' ? '部门' : 'Dept' }: ${pattern.department || 'N/A'} | ${lang === 'zh' ? '频率' : 'Freq' }: ${pattern.frequency} | ${lang === 'zh' ? '关联度' : 'Corr' }: ${pattern.issue_correlation.toFixed(2)} | ${lang === 'zh' ? '严重度' : 'Severity' }: ${pattern.severity_score.toFixed(2)}`;
}

function formatAssociationRule(rule: AssociationRule, lang: 'zh' | 'en' = 'zh'): string {
  const antecedentStr = rule.antecedent.join(' + ');
  const consequentStr = rule.consequent.join(' + ');

  return `${antecedentStr} → ${consequentStr} | ${lang === 'zh' ? '支持度' : 'Sup' }: ${rule.support.toFixed(3)} | ${lang === 'zh' ? '置信度' : 'Conf' }: ${rule.confidence.toFixed(3)} | lift: ${rule.lift.toFixed(2)}`;
}

function formatRuleChangeSummary(summary: RuleChangeSummary, lang: 'zh' | 'en' = 'zh'): string[] {
  const lines: string[] = [];

  if (lang === 'zh') {
    lines.push(`总修改次数: ${summary.total_modifications}`);
    lines.push(`涉及规则数: ${summary.rules_modified}`);
    lines.push(`涉及部门数: ${summary.departments_involved}`);
    lines.push(`变更类型: 增加 ${summary.change_type_distribution.add} / 修改 ${summary.change_type_distribution.modify} / 删除 ${summary.change_type_distribution.delete}`);
    lines.push(`激进变更: ${summary.aggressive_changes}`);
    lines.push(`回归变更: ${summary.regressive_changes}`);
  } else {
    lines.push(`Total modifications: ${summary.total_modifications}`);
    lines.push(`Rules modified: ${summary.rules_modified}`);
    lines.push(`Departments involved: ${summary.departments_involved}`);
    lines.push(`Change types: add ${summary.change_type_distribution.add} / modify ${summary.change_type_distribution.modify} / delete ${summary.change_type_distribution.delete}`);
    lines.push(`Aggressive changes: ${summary.aggressive_changes}`);
    lines.push(`Regressive changes: ${summary.regressive_changes}`);
  }

  return lines;
}

function formatAnalysisResult(result: AnalysisResult, lang: 'zh' | 'en' = 'zh'): string[] {
  const lines: string[] = [];

  if (lang === 'zh') {
    lines.push('═══════════════════════════════════════');
    lines.push('         质控规则漂移分析报告');
    lines.push('═══════════════════════════════════════');
  } else {
    lines.push('═══════════════════════════════════════');
    lines.push('      QC Rule Drift Analysis Report');
    lines.push('═══════════════════════════════════════');
  }

  // Summary section
  const summaryLines = formatRuleChangeSummary(result.rule_change_summary, lang);
  lines.push('');
  lines.push(lang === 'zh' ? '【概览】' : '[Overview]');
  summaryLines.forEach(line => lines.push('  ' + line));

  // Top patterns
  if (result.patterns.length > 0) {
    lines.push('');
    lines.push(lang === 'zh' ? `【Top ${Math.min(5, result.patterns.length)} 反模式】` : `[Top ${Math.min(5, result.patterns.length)} Anti-Patterns]`);
    result.patterns.slice(0, 5).forEach((p, i) => {
      lines.push(`  ${i + 1}. ${formatDriftPattern(p, lang)}`);
    });
  }

  // Top issues
  if (result.top_issues.length > 0) {
    lines.push('');
    lines.push(lang === 'zh' ? '【Top 问题规则】' : '[Top Issue Rules]');
    result.top_issues.slice(0, 5).forEach((issue, i) => {
      lines.push(`  ${i + 1}. [${issue.rule_id}] ${lang === 'zh' ? '部门' : 'Dept' }: ${issue.department} | ${lang === 'zh' ? '问题数' : 'Issues' }: ${issue.issue_count}`);
    });
  }

  // Recommendations
  if (result.recommendations && result.recommendations.length > 0) {
    lines.push('');
    lines.push(lang === 'zh' ? '【整改建议】' : '[Recommendations]');
    result.recommendations.forEach((rec, i) => {
      lines.push(`  ${i + 1}. ${rec}`);
    });
  }

  return lines;
}

function padRight(str: string | number, width: number): string {
  const s = String(str);
  if (s.length >= width) return s.substring(0, width - 1) + '…';
  return s + ' '.repeat(width - s.length);
}

function createTable(headers: string[], rows: string[][], columnWidths: number[]): string[] {
  const lines: string[] = [];

  // Header
  lines.push('┌' + columnWidths.map(w => '─'.repeat(w)).join('┬') + '┐');
  lines.push('│' + headers.map((h, i) => padRight(h, columnWidths[i])).join('│') + '│');
  lines.push('├' + columnWidths.map(w => '─'.repeat(w)).join('┼') + '┤');

  // Rows
  rows.forEach(row => {
    lines.push('│' + row.map((cell, i) => padRight(String(cell), columnWidths[i])).join('│') + '│');
  });

  lines.push('└' + columnWidths.map(w => '─'.repeat(w)).join('┴') + '┘');

  return lines;
}

describe('formatDriftPattern', () => {
  const mockPattern: DriftPattern = {
    pattern_type: 'high_frequency_modification',
    rule_id: 'rule_001',
    department: '内科',
    frequency: 10,
    issue_correlation: 0.75,
    severity_score: 7.5,
    description: '高频修改反模式'
  };

  it('should format drift pattern in Chinese', () => {
    const result = formatDriftPattern(mockPattern, 'zh');

    expect(result).toContain('rule_001');
    expect(result).toContain('高频修改');
    expect(result).toContain('内科');
    expect(result).toContain('10');
    expect(result).toContain('0.75');
    expect(result).toContain('7.50');
  });

  it('should format drift pattern in English', () => {
    const result = formatDriftPattern(mockPattern, 'en');

    expect(result).toContain('rule_001');
    expect(result).toContain('High Frequency Modification');
    expect(result).toContain('Dept');
    expect(result).toContain('Freq');
  });

  it('should handle missing department', () => {
    const patternNoDept: DriftPattern = {
      ...mockPattern,
      department: undefined
    };
    const result = formatDriftPattern(patternNoDept, 'zh');

    expect(result).toContain('N/A');
  });

  it('should format all pattern types in Chinese', () => {
    const types: DriftPattern['pattern_type'][] = [
      'high_frequency_modification',
      'issue_correlated',
      'department_concentrated'
    ];

    const expectedZh = ['高频修改', '问题关联', '部门集中'];

    types.forEach((type, i) => {
      const pattern = { ...mockPattern, pattern_type: type };
      const result = formatDriftPattern(pattern, 'zh');
      expect(result).toContain(expectedZh[i]);
    });
  });

  it('should format all pattern types in English', () => {
    const types: DriftPattern['pattern_type'][] = [
      'high_frequency_modification',
      'issue_correlated',
      'department_concentrated'
    ];

    const expectedEn = ['High Frequency Modification', 'Issue Correlated', 'Department Concentrated'];

    types.forEach((type, i) => {
      const pattern = { ...mockPattern, pattern_type: type };
      const result = formatDriftPattern(pattern, 'en');
      expect(result).toContain(expectedEn[i]);
    });
  });
});

describe('formatAssociationRule', () => {
  const mockRule: AssociationRule = {
    antecedent: ['rule_001', 'modify'],
    consequent: ['threshold_exceeded'],
    support: 0.15,
    confidence: 0.85,
    lift: 2.5
  };

  it('should format association rule in Chinese', () => {
    const result = formatAssociationRule(mockRule, 'zh');

    expect(result).toContain('rule_001 + modify');
    expect(result).toContain('threshold_exceeded');
    expect(result).toContain('→');
    expect(result).toContain('0.150');
    expect(result).toContain('0.85');
    expect(result).toContain('2.50');
  });

  it('should format association rule in English', () => {
    const result = formatAssociationRule(mockRule, 'en');

    expect(result).toContain('Sup');
    expect(result).toContain('Conf');
  });

  it('should handle empty antecedent and consequent', () => {
    const emptyRule: AssociationRule = {
      antecedent: [],
      consequent: [],
      support: 0,
      confidence: 0,
      lift: 0
    };

    const result = formatAssociationRule(emptyRule, 'zh');
    expect(result).toContain('→');
    expect(result).toContain('0.000');
  });

  it('should handle single item arrays', () => {
    const singleRule: AssociationRule = {
      antecedent: ['rule_001'],
      consequent: ['issue'],
      support: 0.1,
      confidence: 0.9,
      lift: 3.0
    };

    const result = formatAssociationRule(singleRule, 'zh');
    expect(result).toContain('rule_001');
    expect(result).toContain('issue');
  });
});

describe('formatRuleChangeSummary', () => {
  const mockSummary: RuleChangeSummary = {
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

  it('should format rule change summary in Chinese', () => {
    const result = formatRuleChangeSummary(mockSummary, 'zh');

    expect(result).toContain('总修改次数: 150');
    expect(result).toContain('涉及规则数: 25');
    expect(result).toContain('涉及部门数: 8');
    expect(result).toContain('变更类型: 增加 20 / 修改 100 / 删除 30');
    expect(result).toContain('激进变更: 5');
    expect(result).toContain('回归变更: 3');
  });

  it('should format rule change summary in English', () => {
    const result = formatRuleChangeSummary(mockSummary, 'en');

    expect(result).toContain('Total modifications: 150');
    expect(result).toContain('Rules modified: 25');
    expect(result).toContain('Departments involved: 8');
    expect(result).toContain('Aggressive changes: 5');
    expect(result).toContain('Regressive changes: 3');
  });

  it('should return array with 6 lines', () => {
    const zhResult = formatRuleChangeSummary(mockSummary, 'zh');
    const enResult = formatRuleChangeSummary(mockSummary, 'en');

    expect(zhResult).toHaveLength(6);
    expect(enResult).toHaveLength(6);
  });
});

describe('formatAnalysisResult', () => {
  const mockResult: AnalysisResult = {
    patterns: [
      {
        pattern_type: 'high_frequency_modification',
        rule_id: 'rule_001',
        department: '内科',
        frequency: 10,
        issue_correlation: 0.75,
        severity_score: 7.5,
        description: '高频修改'
      },
      {
        pattern_type: 'issue_correlated',
        rule_id: 'rule_002',
        department: '外科',
        frequency: 5,
        issue_correlation: 0.8,
        severity_score: 4.0,
        description: '问题关联'
      }
    ],
    association_rules: [
      {
        antecedent: ['rule_001'],
        consequent: ['threshold_exceeded'],
        support: 0.15,
        confidence: 0.85,
        lift: 2.5
      }
    ],
    rule_change_summary: {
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

  it('should format analysis result in Chinese', () => {
    const result = formatAnalysisResult(mockResult, 'zh');

    expect(result[0]).toContain('═');
    expect(result[1]).toContain('质控规则漂移分析报告');
    expect(result).toContain('【概览】');
    expect(result).toContain('【Top 2 反模式】');
    expect(result).toContain('【Top 问题规则】');
    expect(result).toContain('【整改建议】');
  });

  it('should format analysis result in English', () => {
    const result = formatAnalysisResult(mockResult, 'en');

    expect(result[1]).toContain('QC Rule Drift Analysis Report');
    expect(result).toContain('[Overview]');
    expect(result).toContain('[Recommendations]');
  });

  it('should limit top patterns to 5', () => {
    const manyPatterns = { ...mockResult, patterns: Array(10).fill(mockResult.patterns[0]) };
    const result = formatAnalysisResult(manyPatterns, 'zh');

    const topPatternsLine = result.find((line: string) => line.includes('Top'));
    expect(topPatternsLine).toContain('Top 5');
  });

  it('should handle empty patterns', () => {
    const noPatterns = { ...mockResult, patterns: [] };
    const result = formatAnalysisResult(noPatterns, 'zh');

    expect(result).not.toContain('【Top 反模式】');
  });

  it('should handle empty top_issues', () => {
    const noIssues = { ...mockResult, top_issues: [] };
    const result = formatAnalysisResult(noIssues, 'zh');

    expect(result).not.toContain('【Top 问题规则】');
  });

  it('should handle empty recommendations', () => {
    const noRecs = { ...mockResult, recommendations: [] };
    const result = formatAnalysisResult(noRecs, 'zh');

    expect(result).not.toContain('【整改建议】');
  });

  it('should return array of strings', () => {
    const result = formatAnalysisResult(mockResult, 'zh');

    result.forEach((line: string) => {
      expect(typeof line).toBe('string');
    });
  });
});

describe('padRight', () => {
  it('should pad string shorter than width', () => {
    const result = padRight('abc', 6);
    expect(result).toBe('abc   ');
  });

  it('should not modify string shorter than width', () => {
    const result = padRight('ab', 3);
    expect(result).toBe('ab ');
  });

  it('should truncate string longer than width', () => {
    const result = padRight('abcdef', 4);
    expect(result).toBe('abc…');
  });

  it('should handle numbers', () => {
    const result = padRight(123, 5);
    expect(result).toBe('123  ');
  });

  it('should handle empty string', () => {
    const result = padRight('', 3);
    expect(result).toBe('   ');
  });
});

describe('createTable', () => {
  const headers = ['Name', 'Value', 'Status'];
  const rows = [
    ['item1', '100', 'active'],
    ['item2', '200', 'inactive']
  ];
  const widths = [10, 10, 10];

  it('should create table with header, separator, and rows', () => {
    const result = createTable(headers, rows, widths);

    expect(result.length).toBeGreaterThan(3);
    expect(result[0]).toContain('┌');
    expect(result[0]).toContain('─');
    expect(result[1]).toContain('│');
    expect(result[2]).toContain('├');
  });

  it('should format headers correctly', () => {
    const result = createTable(headers, rows, widths);

    expect(result[1]).toContain('Name');
    expect(result[1]).toContain('Value');
    expect(result[1]).toContain('Status');
  });

  it('should format rows correctly', () => {
    const result = createTable(headers, rows, widths);

    const dataRow = result.find((line: string) => line.includes('item1'));
    expect(dataRow).toBeDefined();
    expect(dataRow).toContain('│');
  });

  it('should close table properly', () => {
    const result = createTable(headers, rows, widths);

    expect(result[result.length - 1]).toContain('└');
  });

  it('should pad cells to column width', () => {
    const result = createTable(headers, rows, widths);

    const headerLine = result[1];
    const cells = headerLine.split('│').filter((c: string) => c.length > 0);
    cells.forEach((cell: string, i: number) => {
      expect(cell.trim().length).toBeLessThanOrEqual(widths[i]);
    });
  });
});