/**
 * Node.js configuration loader
 * Supports YAML and JSON config files
 */

import * as fs from 'fs';
import * as path from 'path';
import * as yaml from 'js-yaml';

export interface CLIConfig {
  windowDays: number;
  minSupport: number;
  minConfidence: number;
  weightModifyFreq: number;
  weightIssueCorrelation: number;
  weightSeverity: number;
  outputDir: string;
  logLevel: string;
  logFile: string;
  dateFormat: string;
  csvEncoding: string;
  outlierZThreshold: number;
  outlierIqrMultiplier: number;
  lang: 'zh' | 'en';
}

export function loadConfig(configPath: string): CLIConfig {
  const ext = path.extname(configPath).toLowerCase();
  const content = fs.readFileSync(configPath, 'utf-8');

  let data: any;
  if (ext === '.yaml' || ext === '.yml') {
    data = yaml.load(content);
  } else if (ext === '.json') {
    data = JSON.parse(content);
  } else {
    throw new Error(`Unsupported config file format: ${ext}`);
  }

  // Return with defaults for any missing fields
  return {
    windowDays: data.window_days ?? 7,
    minSupport: data.min_support ?? 0.05,
    minConfidence: data.min_confidence ?? 0.5,
    weightModifyFreq: data.weight_modify_freq ?? 0.3,
    weightIssueCorrelation: data.weight_issue_correlation ?? 0.4,
    weightSeverity: data.weight_severity ?? 0.3,
    outputDir: data.output_dir ?? 'output',
    logLevel: data.log_level ?? 'INFO',
    logFile: data.log_file ?? 'logs/qc-drift-miner.log',
    dateFormat: data.date_format ?? '%Y-%m-%d %H:%M:%S',
    csvEncoding: data.csv_encoding ?? 'utf-8',
    outlierZThreshold: data.outlier_z_threshold ?? 2.5,
    outlierIqrMultiplier: data.outlier_iqr_multiplier ?? 1.5,
    lang: data.lang ?? 'zh',
  };
}

export function loadConfigIfExists(configPath?: string): CLIConfig | null {
  if (!configPath) return null;
  if (!fs.existsSync(configPath)) return null;
  try {
    return loadConfig(configPath);
  } catch (e) {
    console.error(`Failed to load config from ${configPath}:`, e);
    return null;
  }
}