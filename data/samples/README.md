# 示例数据说明

本目录包含用于测试和演示的模拟数据。

## 数据文件

### sample_audit_log.csv

审计日志文件，记录质控规则的修改操作。

**字段说明**：
- `operator_id`: 操作员ID
- `timestamp`: 操作时间（格式：YYYY-MM-DD HH:MM:SS）
- `rule_id`: 规则ID（如 rule_001, rule_002 等）
- `change_type`: 变更类型（add/modify/delete）
- `before_state`: 修改前的状态
- `after_state`: 修改后的状态
- `department`: 所属部门（内科/外科/急诊科）

**数据规模**：
- 约 70 条记录
- 时间跨度：2026-01-05 至 2026-04-30（约 4 个月）
- 涉及约 27 个不同规则
- 3 个部门

**包含的关联模式**（用于验证挖掘效果）：
- rule_001 在内科被反复修改阈值（从 80 降到 45），每次修改后问题数量增加
- rule_003 在内科的天数限制反复调整，与 duration_violation 问题相关
- rule_002 在外科的启用状态多次切换，与 config_error 和 enabled_conflict 问题关联

### sample_issues.csv

质控问题记录文件，记录检测到的质控问题。

**字段说明**：
- `issue_id`: 问题ID
- `timestamp`: 发生时间（格式：YYYY-MM-DD HH:MM:SS）
- `rule_id`: 关联的规则ID
- `department`: 所属部门
- `issue_type`: 问题类型（threshold_exceeded/duration_violation/config_error 等）
- `severity`: 严重程度（low/medium/high/critical）
- `description`: 问题描述

**数据规模**：
- 135 条记录
- 时间跨度：2026-01-06 至 2026-04-30
- 涉及约 15 种问题类型

## 验证方法

运行完整分析流程后，应能挖掘出以下关联：

1. **高频修改规则**: rule_001（修改次数最多）
2. **问题关联规则**: rule_001 修改后 threshold_exceeded 问题增加
3. **部门集中模式**: 内科的 threshold_exceeded 问题占比较高

## 使用方法

```bash
# Python 分析
python -m qc_rule_drift.main --audit-log data/samples/sample_audit_log.csv --issues data/samples/sample_issues.csv --output output/

# Node.js CLI
node dist/cli.js analyze --audit-log data/samples/sample_audit_log.csv --issues data/samples/sample_issues.csv --output output/
```