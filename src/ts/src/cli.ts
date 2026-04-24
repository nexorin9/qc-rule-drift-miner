/**
 * Node.js CLI for qc-rule-drift-miner
 * Calls Python backend and displays results with colored output
 */

import { spawn } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';
import chalk from 'chalk';
import inquirer from 'inquirer';
import { CLIArgs, AnalysisResult, InteractiveAnswers } from './types';
import { formatAnalysisResult } from './formatters';
import { loadConfigIfExists, CLIConfig } from './config-loader';
import { initDefaultTranslations, t, Lang } from './i18n';

// Initialize translations with defaults
initDefaultTranslations();

/**
 * Interactive mode: ask questions and run analysis with filtered parameters
 */
async function runInteractiveMode(config: CLIConfig | null): Promise<{ args: Partial<CLIArgs>; answers: InteractiveAnswers }> {
  console.error(chalk.cyan('\n=== 交互式分析模式 ==='));

  const answers = await inquirer.prompt([
    {
      type: 'list',
      name: 'department',
      message: '请选择部门（可选，全部则直接回车）：',
      choices: [
        { name: '全部部门', value: '' },
        { name: '内科', value: '内科' },
        { name: '外科', value: '外科' },
        { name: '儿科', value: '儿科' },
        { name: '妇产科', value: '妇产科' },
        { name: '急诊科', value: '急诊科' }
      ],
      default: ''
    },
    {
      type: 'list',
      name: 'ruleType',
      message: '请选择规则类型（可选）：',
      choices: [
        { name: '全部类型', value: '' },
        { name: '高频修改规则', value: 'high_frequency_modification' },
        { name: '问题关联规则', value: 'issue_correlated' },
        { name: '部门集中规则', value: 'department_concentrated' }
      ],
      default: ''
    },
    {
      type: 'list',
      name: 'timeRange',
      message: '请选择时间范围：',
      choices: [
        { name: '最近1个月', value: '30' },
        { name: '最近3个月', value: '90' },
        { name: '最近6个月', value: '180' },
        { name: '全部时间', value: '0' }
      ],
      default: '90'
    },
    {
      type: 'number',
      name: 'topN',
      message: '显示前N条结果（默认10）：',
      default: 10,
      when: (answers: InteractiveAnswers) => true
    },
    {
      type: 'list',
      name: 'exportFormat',
      message: '选择导出格式：',
      choices: [
        { name: 'JSON', value: 'json' },
        { name: 'HTML', value: 'html' },
        { name: 'PDF', value: 'pdf' },
        { name: 'Excel', value: 'excel' },
        { name: '全部格式', value: 'all' }
      ],
      default: 'all'
    }
  ]);

  console.error(chalk.cyan(`\n已选择：部门=${answers.department || '全部'}, 类型=${answers.ruleType || '全部'}, 时间范围=${answers.timeRange}天`));

  // Build CLI args with interactive answers
  const args: Partial<CLIArgs> = {
    auditLog: '',
    issues: '',
    output: ''
  };

  return { args, answers };
}

/**
 * Filter analysis results based on interactive answers
 */
function filterResults(result: AnalysisResult, answers: InteractiveAnswers): AnalysisResult {
  let filtered = { ...result };

  if (answers.department) {
    filtered.patterns = result.patterns.filter(p =>
      !p.department || p.department === answers.department
    );
  }

  if (answers.ruleType) {
    filtered.patterns = filtered.patterns.filter(p =>
      p.pattern_type === answers.ruleType
    );
  }

  if (answers.topN && answers.topN > 0) {
    filtered.patterns = filtered.patterns.slice(0, answers.topN);
  }

  return filtered;
}

/**
 * Export current view to file
 */
function exportCurrentView(result: AnalysisResult, output: string, format: string): void {
  if (format === 'json' || format === 'both') {
    const jsonPath = path.join(output, 'filtered_results.json');
    fs.writeFileSync(jsonPath, JSON.stringify(result, null, 2));
    console.error(chalk.green(`[Node.js] JSON 已导出到: ${jsonPath}`));
  }

  if (format === 'html' || format === 'both') {
    // For HTML, we would need to call the Python HTML exporter
    // This is a simplified version - the full implementation would invoke Python
    console.error(chalk.yellow('[Node.js] HTML 导出需要调用 Python 模块'));
  }
}

/**
 * Check if required tools are available
 */
async function checkPrerequisites(): Promise<{ python: boolean; node: boolean }> {
  return new Promise((resolve) => {
    let pythonAvailable = false;
    let nodeAvailable = true; // We know node is running

    const checkPython = spawn('python', ['--version'], { shell: true });
    checkPython.on('close', (code) => {
      pythonAvailable = code === 0;
      resolve({ python: pythonAvailable, node: nodeAvailable });
    });
    checkPython.on('error', () => {
      pythonAvailable = false;
      resolve({ python: false, node: true });
    });
  });
}

/**
 * Run Python analysis
 */
function runPythonAnalysis(args: CLIArgs, config: CLIConfig | null): Promise<AnalysisResult> {
  return new Promise((resolve, reject) => {
    // Use Python module invocation with proper PYTHONPATH
    const projectRoot = path.join(__dirname, '..', '..', '..');
    const pythonDir = path.join(projectRoot, 'src', 'python');

    // Use config values or CLI args
    const windowDays = config?.windowDays ?? args.windowDays ?? 7;
    const minSupport = config?.minSupport ?? args.minSupport ?? 0.05;
    const minConfidence = config?.minConfidence ?? args.minConfidence ?? 0.5;

    const pythonArgs = [
      '-m', 'qc_rule_drift.main',
      '--audit-log', path.resolve(projectRoot, args.auditLog),
      '--issues', path.resolve(projectRoot, args.issues),
      '--output', path.resolve(projectRoot, args.output),
      '--window-days', String(windowDays),
      '--min-support', String(minSupport),
      '--min-confidence', String(minConfidence),
      '--format', args.format || 'json'
    ];

    // Add config file path if loaded
    if (config) {
      const configPath = path.join(projectRoot, 'config.yaml.example');
      pythonArgs.push('--config', configPath);
    }

    console.error(chalk.blue('[Node.js] Starting Python analysis...'));

    // Set PYTHONPATH to src/python so the module can be found
    const env = { ...process.env, PYTHONPATH: pythonDir };

    const pythonProcess = spawn('python', pythonArgs, {
      shell: true,
      cwd: pythonDir,
      env: env
    });

    let stdout = '';
    let stderr = '';

    pythonProcess.stdout.on('data', (data) => {
      stdout += data.toString();
    });

    pythonProcess.stderr.on('data', (data) => {
      stderr += data.toString();
    });

    pythonProcess.on('close', (code) => {
      if (code !== 0) {
        console.error(chalk.red('[Node.js] Python process failed:'), stderr);
        reject(new Error(`Python analysis failed with code ${code}`));
        return;
      }

      try {
        // Parse JSON output from Python
        const result = JSON.parse(stdout.trim());
        resolve(result);
      } catch (e) {
        console.error(chalk.red('[Node.js] Failed to parse Python output:'), stdout.substring(0, 500));
        reject(new Error('Failed to parse Python JSON output'));
      }
    });

    pythonProcess.on('error', (err) => {
      console.error(chalk.red('[Node.js] Failed to start Python:'), err.message);
      reject(err);
    });
  });
}

/**
 * Display results with colors
 */
function displayResults(result: AnalysisResult, useJson: boolean, lang: 'zh' | 'en'): void {
  if (useJson) {
    console.log(JSON.stringify(result, null, 2));
    return;
  }

  const lines = formatAnalysisResult(result, lang);
  const langKey = lang as Lang;

  // Apply chalk styling with i18n
  console.log(chalk.cyan.bold(lines[0])); // Header
  console.log(chalk.cyan.bold(lines[1]));
  console.log(chalk.cyan.bold(lines[2]));

  for (let i = 3; i < lines.length; i++) {
    const line = lines[i];
    if (line.startsWith('[') || line.startsWith('【')) {
      console.log(chalk.yellow.bold(line));
    } else if (line.match(/^\s*\d+\./)) {
      console.log(chalk.green(line));
    } else if (line.match(/总修改|涉及规则|涉及部门|变更类型|激进|回归|Total modifications|Rules involved/)) {
      console.log(chalk.white(line));
    } else if (line.match(/整改建议|Recommendations/)) {
      console.log(chalk.magenta.bold(line));
    } else {
      console.log(chalk.gray(line));
    }
  }
}

/**
 * Main CLI entry point
 */
async function main(argv: string[]): Promise<number> {
  try {
    // Parse arguments
    const args: CLIArgs = {
      auditLog: '',
      issues: '',
      output: '',
      json: false,
      lang: 'zh'
    };

    // Simple argument parsing for common use cases
    for (let i = 0; i < argv.length; i++) {
      if (argv[i] === '--audit-log' && argv[i + 1]) args.auditLog = argv[++i];
      else if (argv[i] === '--issues' && argv[i + 1]) args.issues = argv[++i];
      else if (argv[i] === '--output' && argv[i + 1]) args.output = argv[++i];
      else if (argv[i] === '--json') args.json = true;
      else if (argv[i] === '--lang' && argv[i + 1]) args.lang = argv[++i] as 'zh' | 'en';
      else if (argv[i] === '--window-days' && argv[i + 1]) args.windowDays = parseInt(argv[++i]);
      else if (argv[i] === '--min-support' && argv[i + 1]) args.minSupport = parseFloat(argv[++i]);
      else if (argv[i] === '--min-confidence' && argv[i + 1]) args.minConfidence = parseFloat(argv[++i]);
      else if (argv[i] === '--format' && argv[i + 1]) args.format = argv[++i] as any;
    }

    // Load config file if provided
    let config: CLIConfig | null = null;
    for (let i = 0; i < argv.length; i++) {
      if (argv[i] === '--config' && argv[i + 1]) {
        config = loadConfigIfExists(argv[i + 1]);
        if (config) {
          console.error(chalk.blue(`[Node.js] Loaded config from: ${argv[i + 1]}`));
        }
        break;
      }
    }

    // Check for interactive mode
    let interactiveAnswers: InteractiveAnswers | null = null;
    for (let i = 0; i < argv.length; i++) {
      if (argv[i] === '--interactive') {
        const { args: interactiveArgs, answers } = await runInteractiveMode(config);
        Object.assign(args, interactiveArgs);
        interactiveAnswers = answers;
        break;
      }
    }

    // Validate required args
    if (!args.auditLog || !args.issues || !args.output) {
      console.error(chalk.red('Error: --audit-log, --issues, and --output are required'));
      console.error('Usage: node cli.js --audit-log <path> --issues <path> --output <dir> [--interactive]');
      return 1;
    }

    // Check prerequisites
    const { python } = await checkPrerequisites();
    if (!python) {
      console.error(chalk.red('[Node.js] Python is not available. Please install Python 3.9+'));
      return 1;
    }

    console.error(chalk.blue('[Node.js] QC Rule Drift Miner CLI starting...'));
    console.error(chalk.blue(`[Node.js] Audit log: ${args.auditLog}`));
    console.error(chalk.blue(`[Node.js] Issues: ${args.issues}`));
    console.error(chalk.blue(`[Node.js] Output: ${args.output}`));

    // Ensure output directory exists
    if (!fs.existsSync(args.output)) {
      fs.mkdirSync(args.output, { recursive: true });
    }

    // Run analysis with config
    const result = await runPythonAnalysis(args, config);

    // Apply interactive filters if in interactive mode
    const finalResult = interactiveAnswers ? filterResults(result, interactiveAnswers) : result;

    // Export current view if in interactive mode
    if (interactiveAnswers) {
      exportCurrentView(finalResult, args.output, interactiveAnswers.exportFormat || 'json');
    }

    // Display results (use lang from config or args)
    const lang = config?.lang ?? args.lang ?? 'zh';
    displayResults(finalResult, args.json || false, lang);

    console.error(chalk.green('[Node.js] Analysis complete!'));
    return 0;
  } catch (error) {
    console.error(chalk.red('[Node.js] Error:'), error instanceof Error ? error.message : String(error));
    return 1;
  }
}

// Export for testing
export { main, runPythonAnalysis, displayResults };

// Run if executed directly
if (require.main === module) {
  main(process.argv.slice(2)).then((exitCode) => {
    process.exit(exitCode);
  }).catch((err) => {
    console.error(chalk.red('[Node.js] Fatal error:'), err);
    process.exit(1);
  });
}