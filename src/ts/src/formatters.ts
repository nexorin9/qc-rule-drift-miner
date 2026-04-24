/**
 * Formatters for CLI output
 */

import { DriftPattern, AssociationRule, RuleChangeSummary, AnalysisResult } from './types';

/**
 * Format a drift pattern for display
 */
export function formatDriftPattern(pattern: DriftPattern, lang: 'zh' | 'en' = 'zh'): string {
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

/**
 * Format an association rule for display
 */
export function formatAssociationRule(rule: AssociationRule, lang: 'zh' | 'en' = 'zh'): string {
  const antecedentStr = rule.antecedent.join(' + ');
  const consequentStr = rule.consequent.join(' + ');

  return `${antecedentStr} → ${consequentStr} | ${lang === 'zh' ? '支持度' : 'Sup' }: ${rule.support.toFixed(3)} | ${lang === 'zh' ? '置信度' : 'Conf' }: ${rule.confidence.toFixed(3)} | lift: ${rule.lift.toFixed(2)}`;
}

/**
 * Format rule change summary
 */
export function formatRuleChangeSummary(summary: RuleChangeSummary, lang: 'zh' | 'en' = 'zh'): string[] {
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

/**
 * Format analysis result as colored text
 * Handles the actual Python output structure
 */
export function formatAnalysisResult(result: any, lang: 'zh' | 'en' = 'zh'): string[] {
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

  // Summary section from Python 'statistics'
  const stats = result.statistics || {};
  if (lang === 'zh') {
    lines.push('');
    lines.push('【概览】');
    lines.push(`  总审计记录: ${stats.total_audit_entries || 0}`);
    lines.push(`  总问题记录: ${stats.total_issues || 0}`);
    lines.push(`  对齐记录数: ${stats.aligned_records || 0}`);
    lines.push(`  涉及规则数: ${stats.rule_count || 0}`);
    lines.push(`  涉及部门数: ${stats.department_count || 0}`);

    // Change type distribution
    const ctd = stats.change_type_distribution || {};
    const totalChanges = Object.values(ctd).reduce((a: number, b: any) => a + (typeof b === 'number' ? b : 0), 0) as number;
    lines.push(`  变更类型分布: ${totalChanges} 条记录`);
  } else {
    lines.push('');
    lines.push('[Overview]');
    lines.push(`  Total audit entries: ${stats.total_audit_entries || 0}`);
    lines.push(`  Total issues: ${stats.total_issues || 0}`);
    lines.push(`  Aligned records: ${stats.aligned_records || 0}`);
    lines.push(`  Rules involved: ${stats.rule_count || 0}`);
    lines.push(`  Departments involved: ${stats.department_count || 0}`);
  }

  // Top patterns
  const patterns = result.patterns || [];
  if (patterns.length > 0) {
    lines.push('');
    lines.push(lang === 'zh' ? `【Top ${Math.min(5, patterns.length)} 反模式】` : `[Top ${Math.min(5, patterns.length)} Anti-Patterns]`);
    patterns.slice(0, 5).forEach((p: any, i: number) => {
      lines.push(`  ${i + 1}. [${p.rule_id}] ${p.pattern_type} | ${lang === 'zh' ? '频率' : 'Freq' }: ${p.frequency} | ${lang === 'zh' ? '关联度' : 'Corr' }: ${p.issue_correlation?.toFixed(4) || 'N/A'} | ${lang === 'zh' ? '严重度' : 'Severity' }: ${p.severity_score?.toFixed(4) || 'N/A'}`);
    });
  }

  // Association rules
  const rules = result.association_rules || [];
  if (rules.length > 0) {
    lines.push('');
    lines.push(lang === 'zh' ? `【Top ${Math.min(5, rules.length)} 关联规则】` : `[Top ${Math.min(5, rules.length)} Association Rules]`);
    rules.slice(0, 5).forEach((r: any, i: number) => {
      const ant = Array.isArray(r.antecedent) ? r.antecedent.join(' + ') : r.antecedent;
      const cons = Array.isArray(r.consequent) ? r.consequent.join(' + ') : r.consequent;
      lines.push(`  ${i + 1}. ${ant} → ${cons} | ${lang === 'zh' ? '支持' : 'Sup' }: ${r.support?.toFixed(3) || 'N/A'} | ${lang === 'zh' ? '置信' : 'Conf' }: ${r.confidence?.toFixed(3) || 'N/A'}`);
    });
  }

  // Rule changes summary from Python 'rule_changes'
  const ruleChanges = result.rule_changes || {};
  if (Object.keys(ruleChanges).length > 0) {
    lines.push('');
    lines.push(lang === 'zh' ? '【规则变更分析】' : '[Rule Change Analysis]');
    const aggressiveChanges = ruleChanges.aggressive_changes || [];
    const regressiveChanges = ruleChanges.regressive_changes || [];
    lines.push(`  ${lang === 'zh' ? '激进变更事件' : 'Aggressive changes' }: ${aggressiveChanges.length}`);
    lines.push(`  ${lang === 'zh' ? '回归变更事件' : 'Regressive changes' }: ${regressiveChanges.length}`);
  }

  return lines;
}

/**
 * Pad string to fixed width for table display
 */
export function padRight(str: string, width: number): string {
  const s = String(str);
  if (s.length >= width) return s.substring(0, width - 1) + '…';
  return s + ' '.repeat(width - s.length);
}

/**
 * Create a simple text table
 */
export function createTable(headers: string[], rows: string[][], columnWidths: number[]): string[] {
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