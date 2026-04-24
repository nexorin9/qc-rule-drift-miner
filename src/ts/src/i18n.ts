/**
 * Internationalization support for Node.js CLI
 */

import * as fs from 'fs';
import * as path from 'path';

export type Lang = 'zh' | 'en';

interface Translations {
  [key: string]: string;
}

const translations: Record<Lang, Translations> = {
  'zh': {},
  'en': {}
};

// Load translations from JSON files
export function loadTranslations(localesDir: string): void {
  const enPath = path.join(localesDir, 'en.json');
  const zhPath = path.join(localesDir, 'zh.json');

  if (fs.existsSync(enPath)) {
    translations['en'] = JSON.parse(fs.readFileSync(enPath, 'utf-8'));
  }

  if (fs.existsSync(zhPath)) {
    translations['zh'] = JSON.parse(fs.readFileSync(zhPath, 'utf-8'));
  }
}

// Get translation by key
export function t(key: string, lang: Lang = 'zh'): string {
  return translations[lang][key] || translations['zh'][key] || key;
}

// Get translation with format replacements
export function tf(key: string, params: Record<string, string | number>, lang: Lang = 'zh'): string {
  let result = t(key, lang);
  for (const [k, v] of Object.entries(params)) {
    result = result.replace(new RegExp(`\\{${k}\\}`, 'g'), String(v));
  }
  return result;
}

// Export translations for direct access
export function getTranslations(lang: Lang): Translations {
  return translations[lang];
}

// Initialize with default translations (built-in fallback)
export function initDefaultTranslations(): void {
  translations['zh'] = {
    'overview': '【概览统计】',
    'top_patterns': '【Top 反模式排行榜】',
    'heatmap': '【问题类型 × 规则 热力图】',
    'recommendations': '【整改建议】',
    'alignment_summary': '【时序对齐摘要】',
    'no_data': '无数据',
    'no_patterns': '未检测到反模式',
    'no_recommendations': '暂无建议',
    'total_modifications': '总修改次数',
    'unique_rules': '涉及规则数',
    'unique_departments': '涉及部门数',
    'total_issues_aligned': '关联问题数',
    'avg_issues_per_mod': '平均每修改关联问题',
    'report_title': '质控规则漂移分析报告',
  };

  translations['en'] = {
    'overview': '[Overview Statistics]',
    'top_patterns': '[Top Anti-Patterns Ranking]',
    'heatmap': '[Issue Type × Rule Heatmap]',
    'recommendations': '[Recommendations]',
    'alignment_summary': '[Time Alignment Summary]',
    'no_data': 'No data',
    'no_patterns': 'No patterns detected',
    'no_recommendations': 'No recommendations',
    'total_modifications': 'Total modifications',
    'unique_rules': 'Rules involved',
    'unique_departments': 'Departments involved',
    'total_issues_aligned': 'Aligned issues',
    'avg_issues_per_mod': 'Avg issues per modification',
    'report_title': 'QC Rule Drift Analysis Report',
  };
}