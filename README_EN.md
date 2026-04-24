# QC Rule Drift Miner

Analyzes quality control (QC) system's own audit logs to mine workflow anti-patterns where "rules are repeatedly adjusted," discovers correlations between "rule modification → subsequent increase in certain QC issues," and outputs CLI color reports and HTML visualization dashboards.

## Features

- **Audit Log Parsing**: Supports CSV/JSON/Excel format QC rule change audit logs
- **Temporal Alignment**: Aligns rule modifications and QC issue records on a unified timeline
- **Association Rule Mining**: Uses Apriori algorithm to mine "rule change characteristics → issue increase" associations
- **Anti-Pattern Detection**: Detects high-frequency modified rules, issue correlation patterns, department concentration
- **CLI Color Report**: Terminal color output for overview, leaderboards, and suggestion lists
- **HTML Visualization Dashboard**: Timeline, heatmap, interactive filtering

## Tech Stack

- **Python**: Core engine (data parsing, Apriori mining, rule analysis)
- **TypeScript/Node.js**: CLI interface and HTML report bundling

## Installation

### Windows Installation

#### 1. Clone the Project

```bash
git clone <repository-url>
cd qc-rule-drift-miner
```

#### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

> **Requirements**: Python 3.9+

#### 3. Install Node.js Dependencies

```bash
cd src/ts
npm install
```

> **Requirements**: Node.js 16+

#### 4. Build TypeScript

```bash
cd src/ts
npm run build
```

### Linux/macOS Installation

#### 1. Clone the Project

```bash
git clone <repository-url>
cd qc-rule-drift-miner
```

#### 2. Install Python Dependencies

```bash
pip3 install -r requirements.txt
```

> **Requirements**: Python 3.9+

#### 3. Install Node.js Dependencies

```bash
cd src/ts
npm install
```

#### 4. Build TypeScript

```bash
cd src/ts
npm run build
```

## Usage

### Quick Start (Using Sample Data)

```bash
# Enter project directory
cd qc-rule-drift-miner

# Run full analysis (Python + Node.js CLI)
python -m qc_rule_drift.main \
  --audit-log data/samples/sample_audit_log.csv \
  --issues data/samples/sample_issues.csv \
  --output output/
```

### Python Analysis (Core Engine)

```bash
python -m qc_rule_drift.main \
  --audit-log <audit log path> \
  --issues <issues record path> \
  --output <output directory>
```

**Parameter Description**:

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--audit-log` | Audit log file path (CSV/JSON/Excel) | Required |
| `--issues` | QC issue record path (CSV/JSON) | Required |
| `--output` | Output directory path | Required |
| `--window-days` | Days after rule change within which associated issues are considered valid | 7 |
| `--min-support` | Apriori minimum support | 0.05 |
| `--min-confidence` | Apriori minimum confidence | 0.5 |
| `--format` | Output format (json/html/all) | all |

### Node.js CLI (Color Report)

```bash
cd src/ts
node dist/cli.js analyze \
  --audit-log ../../data/samples/sample_audit_log.csv \
  --issues ../../data/samples/sample_issues.csv \
  --output ../../output/
```

**Parameter Description**:

| Parameter | Description |
|-----------|-------------|
| `--audit-log <path>` | Audit log path |
| `--issues <path>` | Issue record path |
| `--output <dir>` | Output directory |
| `--json` | Output raw JSON (no color rendering) |

## Data Format

### Audit Log (CSV)

| Field | Type | Description |
|-------|------|-------------|
| operator_id | string | Operator ID |
| timestamp | datetime | Operation time, format: YYYY-MM-DD HH:MM:SS |
| rule_id | string | Rule ID, e.g., rule_001, rule_002 |
| change_type | enum | Change type: add / modify / delete |
| before_state | string | State before modification (JSON string) |
| after_state | string | State after modification (JSON string) |
| department | string | Department name, e.g., Internal Medicine, Surgery, Pediatrics |

**Sample Data** (sample_audit_log.csv):

```csv
operator_id,timestamp,rule_id,change_type,before_state,after_state,department
user_001,2026-01-15 09:23:45,rule_001,modify,"{threshold:0.8}","{threshold:0.6}",Internal Medicine
user_002,2026-01-16 14:30:00,rule_002,add,"{}","{condition:'age>60'}",Surgery
```

### QC Issue Record (CSV)

| Field | Type | Description |
|-------|------|-------------|
| issue_id | string | Unique issue ID |
| timestamp | datetime | Issue occurrence time |
| rule_id | string | Associated rule ID |
| department | string | Department name |
| issue_type | string | Issue type, e.g., threshold_exceeded, missing_field |
| severity | int | Severity 1-5, higher number = more severe |

**Sample Data** (sample_issues.csv):

```csv
issue_id,timestamp,rule_id,department,issue_type,severity
ISS-0001,2026-01-22 10:00:00,rule_001,Internal Medicine,threshold_exceeded,3
ISS-0002,2026-01-23 08:15:00,rule_001,Internal Medicine,threshold_exceeded,4
```

## Configuration Parameters

### Command Line Parameters

| Parameter | Description | Default | Range |
|-----------|-------------|---------|-------|
| `--window-days` | Association time window (days) | 7 | 1-365 |
| `--min-support` | Minimum support | 0.05 | 0.01-1.0 |
| `--min-confidence` | Minimum confidence | 0.5 | 0.1-1.0 |
| `--min-lift` | Minimum lift | 1.0 | 0.1-10.0 |
| `--format` | Output format | all | json / html / all |

### Configuration File

You can use a YAML configuration file (`config.yaml`) for centralized parameter management. CLI parameters take precedence over the configuration file. See `data/samples/config.yaml.example` for detailed configuration instructions.

## Output Description

### JSON Output (analysis_result.json)

```json
{
  "statistics": {
    "total_modifications": 631,
    "unique_rules": 25,
    "unique_departments": 5,
    "total_issues": 1667,
    "time_range": "2026-01-01 to 2026-04-24"
  },
  "patterns": [
    {
      "pattern_type": "frequently_modified",
      "rule_id": "rule_001",
      "department": "Internal Medicine",
      "frequency": 15,
      "issue_correlation": 0.82,
      "severity_score": 12.3
    }
  ],
  "rule_changes": {
    "rule_001": {
      "total_changes": 15,
      "change_types": {"modify": 12, "add": 3},
      "avg_window_issues": 4.2
    }
  }
}
```

### HTML Report (qc_drift_report.html)

Contains the following modules:

1. **Statistics Overview Cards**: Total modifications, rules involved, departments involved, associated issues
2. **Anti-Pattern Leaderboard**: High-risk rules sorted by severity score
3. **Heatmap Matrix**: Rule × Issue Type association strength visualization
4. **Change Timeline**: Temporal overlay of rule modifications and issue occurrences

### CLI Color Output

```
╔══════════════════════════════════════════════════════════╗
║              QC Rule Drift Mining Report                 ║
╠══════════════════════════════════════════════════════════╣
║  Total Modifications: 631   Rules: 25   Departments: 5  ║
║  Associated Issues: 1667    Time Range: 2026-01 to 2026-04 ║
╚══════════════════════════════════════════════════════════╝

🔥 Top 5 High-Frequency Modified Rules

  #1  rule_001 (Internal Medicine)  15 modifications   82% issue correlation   Severity 12.3
  #2  rule_003 (Surgery)             12 modifications   75% issue correlation   Severity 9.8
  #3  rule_007 (Pediatrics)          10 modifications   68% issue correlation   Severity 7.5

💡 Remediation Suggestions

  1. [High Priority] rule_001 has been repeatedly modified in Internal Medicine, consider freezing and reviewing
  2. [Medium Priority] rule_003 shows significant issue rate increase after modification, consider rolling back to last stable version
  3. [Low Priority] Multiple departments modifying rule_007 simultaneously, consider unifying modification approval process
```

## Example Output (Text Version)

### Running Example

```bash
$ python -m qc_rule_drift.main \
    --audit-log data/samples/sample_audit_log.csv \
    --issues data/samples/sample_issues.csv \
    --output output/

[2026-04-24 20:00:00] Parsing audit log...
  ✓ Parsing complete: 631 records, spanning 120 days
[2026-04-24 20:00:01] Parsing issue records...
  ✓ Parsing complete: 1667 issue records
[2026-04-24 20:00:02] Performing temporal alignment (window=7 days)...
  ✓ Alignment complete: 489 valid associations
[2026-04-24 20:00:03] Running Apriori association mining...
  ✓ Mining complete: 23 association rules discovered
[2026-04-24 20:00:04] Detecting anti-patterns...
  ✓ Detection complete: 8 high-risk patterns discovered
[2026-04-24 20:00:05] Generating reports...
  ✓ JSON report saved: output/analysis_result.json
  ✓ HTML report saved: output/qc_drift_report.html
[2026-04-24 20:00:05] Analysis complete!
```

### HTML Report Preview Description

After opening the HTML report in a browser:

- **Top Navigation Bar**: Project name, generation time, export button
- **Statistics Overview Area**: 4 cards arranged horizontally (total modifications, rules, departments, issues)
- **Anti-Pattern Card Area**: One card per high-risk rule, showing rule ID, department, modification count, severity score
- **Heatmap Area**: Rows = Rule ID, columns = Issue type, color intensity = association strength
- **Timeline Area**: X-axis = time, Y-axis = rule, legend = modification/issue bubbles
- **Bottom**: Footer, version number

## Project Structure

```
qc-rule-drift-miner/
├── src/
│   ├── python/qc_rule_drift/   # Python core engine
│   │   ├── __init__.py
│   │   ├── main.py             # Main entry point
│   │   ├── audit_log_parser.py # Audit log parser
│   │   ├── issue_tracker.py    # Issue record reader
│   │   ├── time_aligner.py     # Temporal alignment tool
│   │   ├── apriori_engine.py   # Apriori mining engine
│   │   ├── pattern_detector.py # Anti-pattern detector
│   │   ├── rule_change_analyzer.py # Rule change analyzer
│   │   ├── cli_reporter.py     # CLI color reporter
│   │   └── html_exporter.py    # HTML exporter
│   └── ts/                     # Node.js CLI
│       ├── src/
│       │   ├── cli.ts          # CLI main entry
│       │   ├── types.ts        # TypeScript type definitions
│       │   ├── formatters.ts   # Formatting utilities
│       │   └── html-bundler.ts # HTML bundler
│       ├── dist/               # Build output
│       ├── package.json
│       └── tsconfig.json
├── data/
│   ├── samples/                 # Sample data
│   │   ├── sample_audit_log.csv
│   │   └── sample_issues.csv
│   └── output/                  # Analysis output
├── templates/                  # HTML templates
├── tests/                      # Test files
│   ├── conftest.py             # pytest configuration
│   ├── test_*.py               # Python unit tests
│   └── ts/                     # TypeScript tests
├── requirements.txt            # Python dependencies
├── pyproject.toml              # Python project configuration
├── README.md
└── LICENSE
```

## FAQ

**Q: Error "ModuleNotFoundError: No module named 'qc_rule_drift'"**

```bash
# Ensure running from project root
cd qc-rule-drift-miner
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python -m qc_rule_drift.main ...
```

**Q: HTML report cannot open, displays garbled characters**

Ensure using a browser that supports UTF-8 encoding (Chrome, Edge, Firefox all support it).

**Q: Association rules are empty**

Try lowering `--min-support` and `--min-confidence` parameter values, or check if there are enough association patterns in the data.

**Q: Node.js CLI reports "Python process failed"**

Ensure Python dependencies are installed and the `python` command is in PATH. Windows users can try using the `python3` command.

## License

MIT

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
