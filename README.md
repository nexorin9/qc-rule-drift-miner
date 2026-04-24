# 质控规则漂移挖掘机

分析质控系统自身审计日志，挖掘「规则被反复调整」的工作流反模式，发现「规则修改 → 某类质控问题随后增加」的关联，输出 CLI 彩色报告和 HTML 可视化看板。

## 功能特性

- **审计日志解析**：支持 CSV/JSON/Excel 格式的质控规则变更审计日志
- **时序对齐**：将规则修改与质控问题记录对齐到统一时间轴
- **关联规则挖掘**：使用 Apriori 算法挖掘「规则修改特征 → 问题增加」关联
- **反模式检测**：发现高频修改规则、问题关联模式、部门集中度等
- **CLI 彩色报告**：终端彩色输出概览、排行榜、建议清单
- **HTML 可视化看板**：时间线、热力图、交互式筛选

## 技术栈

- **Python**：核心引擎（数据解析、Apriori 挖掘、规则分析）
- **TypeScript/Node.js**：CLI 界面和 HTML 报告打包

## 安装

### Windows 安装

#### 1. 克隆项目

```bash
git clone <repository-url>
cd qc-rule-drift-miner
```

#### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

> **要求**：Python 3.9+

#### 3. 安装 Node.js 依赖

```bash
cd src/ts
npm install
```

> **要求**：Node.js 16+

#### 4. 构建 TypeScript

```bash
cd src/ts
npm run build
```

### Linux/macOS 安装

#### 1. 克隆项目

```bash
git clone <repository-url>
cd qc-rule-drift-miner
```

#### 2. 安装 Python 依赖

```bash
pip3 install -r requirements.txt
```

> **要求**：Python 3.9+

#### 3. 安装 Node.js 依赖

```bash
cd src/ts
npm install
```

#### 4. 构建 TypeScript

```bash
cd src/ts
npm run build
```

## 使用方法

### 快速开始（使用示例数据）

```bash
# 进入项目目录
cd qc-rule-drift-miner

# 运行完整分析（Python + Node.js CLI）
python -m qc_rule_drift.main \
  --audit-log data/samples/sample_audit_log.csv \
  --issues data/samples/sample_issues.csv \
  --output output/
```

### Python 分析（核心引擎）

```bash
python -m qc_rule_drift.main \
  --audit-log <审计日志路径> \
  --issues <问题记录路径> \
  --output <输出目录>
```

**参数说明**：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--audit-log` | 审计日志文件路径（CSV/JSON/Excel） | 必填 |
| `--issues` | 质控问题记录路径（CSV/JSON） | 必填 |
| `--output` | 输出目录路径 | 必填 |
| `--window-days` | 规则修改后多少天内的关联问题算有效 | 7 |
| `--min-support` | Apriori 最小支持度 | 0.05 |
| `--min-confidence` | Apriori 最小置信度 | 0.5 |
| `--format` | 输出格式（json/html/all） | all |

### Node.js CLI（彩色报告）

```bash
cd src/ts
node dist/cli.js analyze \
  --audit-log ../../data/samples/sample_audit_log.csv \
  --issues ../../data/samples/sample_issues.csv \
  --output ../../output/
```

**参数说明**：

| 参数 | 说明 |
|------|------|
| `--audit-log <path>` | 审计日志路径 |
| `--issues <path>` | 问题记录路径 |
| `--output <dir>` | 输出目录 |
| `--json` | 输出原始 JSON（不彩色渲染） |

## 数据格式

### 审计日志 (CSV)

| 字段 | 类型 | 说明 |
|------|------|------|
| operator_id | string | 操作人 ID |
| timestamp | datetime | 操作时间，格式：YYYY-MM-DD HH:MM:SS |
| rule_id | string | 规则 ID，如 rule_001、rule_002 |
| change_type | enum | 变更类型：add / modify / delete |
| before_state | string | 修改前状态（JSON 字符串） |
| after_state | string | 修改后状态（JSON 字符串） |
| department | string | 部门名称，如 内科、外科、儿科 |

**示例数据**（sample_audit_log.csv）：

```csv
operator_id,timestamp,rule_id,change_type,before_state,after_state,department
user_001,2026-01-15 09:23:45,rule_001,modify,"{threshold:0.8}","{threshold:0.6}",内科
user_002,2026-01-16 14:30:00,rule_002,add,"{}","{condition:'age>60'}",外科
```

### 质控问题记录 (CSV)

| 字段 | 类型 | 说明 |
|------|------|------|
| issue_id | string | 问题唯一 ID |
| timestamp | datetime | 问题发生时间 |
| rule_id | string | 关联的规则 ID |
| department | string | 部门名称 |
| issue_type | string | 问题类型，如 threshold_exceeded、missing_field |
| severity | int | 严重度 1-5，数字越大越严重 |

**示例数据**（sample_issues.csv）：

```csv
issue_id,timestamp,rule_id,department,issue_type,severity
ISS-0001,2026-01-22 10:00:00,rule_001,内科,threshold_exceeded,3
ISS-0002,2026-01-23 08:15:00,rule_001,内科,threshold_exceeded,4
```

## 配置参数

### 命令行参数

| 参数 | 说明 | 默认值 | 取值范围 |
|------|------|--------|----------|
| `--window-days` | 关联时间窗口（天） | 7 | 1-365 |
| `--min-support` | 最小支持度 | 0.05 | 0.01-1.0 |
| `--min-confidence` | 最小置信度 | 0.5 | 0.1-1.0 |
| `--min-lift` | 最小提升度 | 1.0 | 0.1-10.0 |
| `--format` | 输出格式 | all | json / html / all |

### 配置文件

可使用 YAML 配置文件（`config.yaml`）集中管理参数，CLI 参数优先于配置文件。详细配置说明参见 `data/samples/config.yaml.example`。

## 输出说明

### JSON 输出（analysis_result.json）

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
      "department": "内科",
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

### HTML 报告（qc_drift_report.html）

包含以下模块：

1. **统计概览卡片**：总修改次数、涉及规则数、涉及部门数、关联问题数
2. **反模式排行榜**：按严重度评分排序的高风险规则
3. **热力图矩阵**：规则 × 问题类型 关联强度可视化
4. **变更时间线**：规则修改与问题发生的时序叠加图

### CLI 彩色输出

```
╔══════════════════════════════════════════════════════════╗
║           质控规则漂移挖掘报告                           ║
╠══════════════════════════════════════════════════════════╣
║  总修改次数: 631    涉及规则: 25    涉及部门: 5          ║
║  关联问题: 1667     时间范围: 2026-01 至 2026-04         ║
╚══════════════════════════════════════════════════════════╝

🔥 高频修改规则 TOP 5

  #1  rule_001 (内科)      修改 15 次   关联问题率 82%   严重度 12.3
  #2  rule_003 (外科)      修改 12 次   关联问题率 75%   严重度 9.8
  #3  rule_007 (儿科)      修改 10 次   关联问题率 68%   严重度 7.5

💡 整改建议

  1. [高优先级] rule_001 在内科被反复修改，建议冻结该规则并审查
  2. [中优先级] rule_003 修改后问题率显著上升，建议回滚至上一稳定版本
  3. [低优先级] 多个部门同时修改 rule_007，建议统一修改审批流程
```

## 示例输出（文字版）

### 运行示例

```bash
$ python -m qc_rule_drift.main \
    --audit-log data/samples/sample_audit_log.csv \
    --issues data/samples/sample_issues.csv \
    --output output/

[2026-04-24 20:00:00] 正在解析审计日志...
  ✓ 解析完成：631 条记录，跨度 120 天
[2026-04-24 20:00:01] 正在解析问题记录...
  ✓ 解析完成：1667 条问题记录
[2026-04-24 20:00:02] 正在进行时序对齐（窗口=7天）...
  ✓ 对齐完成：489 个有效关联
[2026-04-24 20:00:03] 正在执行 Apriori 关联挖掘...
  ✓ 挖掘完成：发现 23 个关联规则
[2026-04-24 20:00:04] 正在检测反模式...
  ✓ 检测完成：发现 8 个高风险模式
[2026-04-24 20:00:05] 正在生成报告...
  ✓ JSON 报告已保存: output/analysis_result.json
  ✓ HTML 报告已保存: output/qc_drift_report.html
[2026-04-24 20:00:05] 分析完成！
```

### HTML 报告预览描述

HTML 报告在浏览器中打开后显示：

- **顶部导航栏**：包含项目名称、生成时间、导出按钮
- **统计概览区**：4 个卡片横向排列（总修改数、规则数、部门数、问题数）
- **反模式卡片区**：每个高风险规则一个卡片，显示规则 ID、部门、修改次数、严重度评分
- **热力图区**：行=规则 ID，列=问题类型，颜色深浅=关联强度
- **时间线区**：X 轴=时间，Y 轴=规则，图例=修改/问题气泡
- **底部**：页脚信息、版本号

## 项目结构

```
qc-rule-drift-miner/
├── src/
│   ├── python/qc_rule_drift/   # Python 核心引擎
│   │   ├── __init__.py
│   │   ├── main.py             # 主入口
│   │   ├── audit_log_parser.py # 审计日志解析器
│   │   ├── issue_tracker.py    # 问题记录读取器
│   │   ├── time_aligner.py     # 时序对齐工具
│   │   ├── apriori_engine.py   # Apriori 挖掘引擎
│   │   ├── pattern_detector.py # 反模式检测器
│   │   ├── rule_change_analyzer.py # 规则变更分析器
│   │   ├── cli_reporter.py     # CLI 彩色报告
│   │   └── html_exporter.py    # HTML 导出器
│   └── ts/                     # Node.js CLI
│       ├── src/
│       │   ├── cli.ts          # CLI 主入口
│       │   ├── types.ts        # TypeScript 类型定义
│       │   ├── formatters.ts   # 格式化工具
│       │   └── html-bundler.ts # HTML 打包器
│       ├── dist/               # 编译输出
│       ├── package.json
│       └── tsconfig.json
├── data/
│   ├── samples/                 # 示例数据
│   │   ├── sample_audit_log.csv
│   │   └── sample_issues.csv
│   └── output/                  # 分析输出
├── templates/                  # HTML 模板
├── tests/                      # 测试文件
│   ├── conftest.py             # pytest 配置
│   ├── test_*.py               # Python 单元测试
│   └── ts/                     # TypeScript 测试
├── requirements.txt            # Python 依赖
├── pyproject.toml              # Python 项目配置
├── README.md
└── LICENSE
```

## 常见问题

**Q: 运行报错 "ModuleNotFoundError: No module named 'qc_rule_drift'"**

```bash
# 确保在项目根目录运行
cd qc-rule-drift-miner
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python -m qc_rule_drift.main ...
```

**Q: HTML 报告无法打开，显示乱码**

确保使用支持 UTF-8 编码的浏览器打开（Chrome、Edge、Firefox 均支持）。

**Q: 关联规则为空**

尝试降低 `--min-support` 和 `--min-confidence` 参数值，或检查数据中是否存在足够的关联模式。

**Q: Node.js CLI 报错 "Python process failed"**

确保 Python 依赖已安装且 `python` 命令在 PATH 中。Windows 用户可尝试使用 `python3` 命令。

## License

MIT

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |