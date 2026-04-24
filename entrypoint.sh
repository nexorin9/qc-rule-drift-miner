#!/bin/bash
set -e

# Default values
AUDIT_LOG="${AUDIT_LOG:-data/samples/sample_audit_log.csv}"
ISSUES="${ISSUES:-data/samples/sample_issues.csv}"
OUTPUT="${OUTPUT:-output}"
FORMAT="${FORMAT:-all}"
WINDOW_DAYS="${WINDOW_DAYS:-7}"

# Parse command line arguments
if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    echo "Usage: docker run -v /path/to/data:/data qc-rule-drift-miner [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --audit-log PATH    Path to audit log CSV (default: $AUDIT_LOG)"
    echo "  --issues PATH       Path to issues CSV (default: $ISSUES)"
    echo "  --output DIR        Output directory (default: $OUTPUT)"
    echo "  --format FORMAT     Output format: html, json, pdf, excel, all (default: $FORMAT)"
    echo "  --window-days N     Time window in days (default: $WINDOW_DAYS)"
    echo "  --lang LANG         Language: zh, en (default: zh)"
    echo ""
    echo "Examples:"
    echo "  docker run -v /data:/data qc-rule-drift-miner --audit-log /data/audit.csv --issues /data/issues.csv"
    echo "  docker run -v /data:/data qc-rule-drift-miner --format html --output /data/report"
    exit 0
fi

# If arguments are provided, use them
if [ $# -gt 0 ]; then
    exec python -m qc_rule_drift.main "$@"
else
    # Run with defaults
    exec python -m qc_rule_drift.main \
        --audit-log "$AUDIT_LOG" \
        --issues "$ISSUES" \
        --output "$OUTPUT" \
        --format "$FORMAT" \
        --window-days "$WINDOW_DAYS"
fi