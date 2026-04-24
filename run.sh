#!/bin/bash
# =============================================================================
# 质控规则漂移挖掘机 - Unix/Linux/macOS 一键运行脚本
# =============================================================================
# 用法:
#   ./run.sh [审计日志路径] [问题记录路径] [输出目录]
#
# 示例:
#   ./run.sh data/samples/sample_audit_log.csv data/samples/sample_issues.csv output
#   ./run.sh my_audit.csv my_issues.csv my_output
# =============================================================================

set -e

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 设置默认值
AUDIT_LOG="${1:-}"
ISSUES="${2:-}"
OUTPUT_DIR="${3:-}"

# 如果没有提供参数，使用示例数据
if [ -z "$AUDIT_LOG" ]; then
    AUDIT_LOG="data/samples/sample_audit_log.csv"
fi
if [ -z "$ISSUES" ]; then
    ISSUES="data/samples/sample_issues.csv"
fi
if [ -z "$OUTPUT_DIR" ]; then
    OUTPUT_DIR="output"
fi

echo "============================================================================"
echo "质控规则漂移挖掘机"
echo "============================================================================"
echo ""
echo "[配置]"
echo "  审计日志: $AUDIT_LOG"
echo "  问题记录: $ISSUES"
echo "  输出目录: $OUTPUT_DIR"
echo ""

# 检查 Python 是否可用
if ! command -v python &> /dev/null; then
    echo "[错误] Python 未安装或未添加到 PATH"
    exit 1
fi

# 检查 Node.js 是否可用
if ! command -v node &> /dev/null; then
    echo "[错误] Node.js 未安装或未添加到 PATH"
    exit 1
fi

# 创建输出目录
mkdir -p "$OUTPUT_DIR"

# 运行 Python 分析
echo "[步骤 1/2] 运行 Python 分析引擎..."
echo ""

python -m qc_rule_drift.main \
    --audit-log "$AUDIT_LOG" \
    --issues "$ISSUES" \
    --output "$OUTPUT_DIR" \
    --format json

if [ $? -ne 0 ]; then
    echo ""
    echo "[错误] Python 分析失败"
    exit 1
fi

echo ""
echo "[步骤 2/2] 运行 Node.js CLI 报告生成器..."
echo ""

# 检查 Node.js CLI 是否已编译
if [ ! -f "src/ts/dist/cli.js" ]; then
    echo "[警告] Node.js CLI 未编译，正在编译..."
    cd src/ts
    npm run build
    cd ../..
fi

# 运行 Node.js CLI
node src/ts/dist/cli.js --audit-log "$AUDIT_LOG" --issues "$ISSUES" --output "$OUTPUT_DIR"

if [ $? -ne 0 ]; then
    echo ""
    echo "[错误] Node.js CLI 执行失败"
    exit 1
fi

echo ""
echo "============================================================================"
echo "分析完成！输出文件保存在: $OUTPUT_DIR"
echo "============================================================================"
echo ""
echo "生成的报告:"
if [ -f "$OUTPUT_DIR/qc_drift_report.html" ]; then
    echo "  - HTML 报告: $OUTPUT_DIR/qc_drift_report.html"
fi
if [ -f "$OUTPUT_DIR/analysis_result.json" ]; then
    echo "  - JSON 结果: $OUTPUT_DIR/analysis_result.json"
fi
echo ""

exit 0
