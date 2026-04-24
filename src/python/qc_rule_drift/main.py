#!/usr/bin/env python3
"""
质控规则漂移挖掘机 - 主入口
整合所有模块，执行完整分析流程
"""

import argparse
import json
import sys
import logging
from pathlib import Path
from typing import Dict, Any, List

from tqdm import tqdm

from .audit_log_parser import AuditLogParser, AuditLogEntry
from .issue_tracker import IssueTracker, IssueRecord
from .time_aligner import TimeAligner
from .apriori_engine import AprioriEngine, AssociationRule
from .pattern_detector import PatternDetector, DriftPattern
from .rule_change_analyzer import RuleChangeAnalyzer, RuleChange
from .cli_reporter import CLIReporter, Colors
from .html_exporter import HTMLExporter
from .config import Config, load_config
from .i18n import init_i18n
from .risk_scorer import RiskScorer
from .outlier_detector import OutlierDetector
from .pdf_exporter import PDFExporter
from .excel_exporter import ExcelExporter

# 初始化 i18n
i18n = init_i18n('zh')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stderr)
    ]
)
logger = logging.getLogger(__name__)


def parse_arguments() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='质控规则漂移挖掘机 - 分析审计日志，挖掘规则漂移反模式',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python -m qc_rule_drift.main --audit-log data/audit.csv --issues data/issues.csv
  python -m qc_rule_drift.main --audit-log data/audit.csv --issues data/issues.csv --window-days 14 --output ./output
        '''
    )

    parser.add_argument(
        '--audit-log',
        required=True,
        help='审计日志文件路径 (CSV/JSON/Excel)'
    )

    parser.add_argument(
        '--issues',
        required=True,
        help='质控问题记录文件路径 (CSV/JSON/SQLite)'
    )

    parser.add_argument(
        '--window-days',
        type=int,
        default=7,
        help='关联时间窗口天数 (默认: 7)'
    )

    parser.add_argument(
        '--min-support',
        type=float,
        default=0.05,
        help='Apriori 最小支持度 (默认: 0.05)'
    )

    parser.add_argument(
        '--min-confidence',
        type=float,
        default=0.5,
        help='Apriori 最小置信度 (默认: 0.5)'
    )

    parser.add_argument(
        '--output',
        default='./output',
        help='输出目录 (默认: ./output)'
    )

    parser.add_argument(
        '--format',
        choices=['text', 'json', 'html', 'pdf', 'excel', 'all'],
        default='all',
        help='输出格式 (默认: all)'
    )

    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='日志级别 (默认: INFO)'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='详细输出模式'
    )

    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='配置文件路径 (YAML/JSON)'
    )

    parser.add_argument(
        '--lang',
        choices=['zh', 'en'],
        default='zh',
        help='输出语言 (默认: zh)'
    )

    return parser.parse_args()


def build_transaction_matrix(
    audit_entries: List[AuditLogEntry],
    issue_records: List[IssueRecord],
    window_days: int = 7
) -> List[List[str]]:
    """构建事务矩阵用于 Apriori 挖掘

    每行 = 一次规则修改事件
    列特征 = [rule_id, change_type, department, after_issue_count, after_severity_sum]
    """
    transactions = []

    for entry in audit_entries:
        # 提取事务特征
        features = [
            f"rule_{entry.rule_id}",
            f"change_{entry.change_type.value if hasattr(entry.change_type, 'value') else entry.change_type}",
            f"dept_{entry.department}",
        ]

        # 统计时间窗口内关联的问题数
        window_issues = [
            i for i in issue_records
            if (i.timestamp - entry.timestamp).days <= window_days
            and i.timestamp >= entry.timestamp
            and i.rule_id == entry.rule_id
        ]

        # 按问题类型分类
        issue_types = set()
        severity_sum = 0
        for issue in window_issues:
            issue_types.add(f"issue_{issue.issue_type}")
            # severity 是 IssueSeverity 枚举，需要转成数值
            if hasattr(issue.severity, 'to_score'):
                severity_sum += issue.severity.to_score()
            elif isinstance(issue.severity, int):
                severity_sum += issue.severity
            else:
                severity_sum += 1

        features.extend(list(issue_types))
        features.append(f"severity_{min(severity_sum, 10)}")  # 限制最大值为10

        transactions.append(features)

    return transactions


def run_analysis(
    audit_log_path: str,
    issues_path: str,
    window_days: int,
    min_support: float,
    min_confidence: float,
    output_dir: str,
    verbose: bool = False,
    weights: tuple = (0.3, 0.4, 0.3)
) -> Dict[str, Any]:
    """执行完整分析流程"""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    results = {
        'metadata': {
            'audit_log_path': audit_log_path,
            'issues_path': issues_path,
            'window_days': window_days,
            'min_support': min_support,
            'min_confidence': min_confidence,
        },
        'statistics': {},
        'patterns': [],
        'association_rules': [],
        'rule_changes': {},
        'heatmap_data': {},
    }

    # Step 1: 解析审计日志
    logger.info(f"解析审计日志: {audit_log_path}")
    with tqdm(desc="解析审计日志", unit="条") as pbar:
        parser = AuditLogParser()
        audit_entries = parser.parse(audit_log_path)
        pbar.update(len(audit_entries) if audit_entries else 0)

    logger.info(f"共解析 {len(audit_entries)} 条审计记录")

    # Step 2: 解析问题记录
    logger.info(f"解析质控问题记录: {issues_path}")
    with tqdm(desc="解析问题记录", unit="条") as pbar:
        tracker = IssueTracker()
        issue_records = tracker.load(issues_path)
        pbar.update(len(issue_records) if issue_records else 0)

    logger.info(f"共解析 {len(issue_records)} 条问题记录")

    # Step 3: 时间对齐
    logger.info("执行时间对齐...")
    with tqdm(desc="时间对齐", unit="次") as pbar:
        aligner = TimeAligner()
        aligned_data = aligner.align_by_time(
            audit_entries=audit_entries,
            issue_records=issue_records,
            window_days=window_days
        )
        pbar.update(1)

    logger.info(f"对齐完成，生成 {len(aligned_data)} 条关联记录")

    # Step 4: 统计信息
    stats = tracker.get_statistics()
    results['statistics'] = {
        'total_audit_entries': len(audit_entries),
        'total_issues': len(issue_records),
        'aligned_records': len(aligned_data),
        'total_modifications': len(audit_entries),
        'unique_rules': stats.get('rules', []).__len__() if isinstance(stats.get('rules'), list) else 0,
        'unique_departments': stats.get('departments', []).__len__() if isinstance(stats.get('departments'), list) else 0,
        'total_issues_aligned': len(aligned_data),
        'change_type_distribution': stats.get('by_type', {}),
    }

    # Step 5: Apriori 挖掘
    logger.info("执行 Apriori 关联规则挖掘...")
    with tqdm(desc="Apriori 挖掘", unit="次") as pbar:
        transactions = build_transaction_matrix(audit_entries, issue_records, window_days)

        if len(transactions) < 10:
            logger.warning(f"事务数量不足 ({len(transactions)}), 无法进行有效挖掘")
            results['association_rules'] = []
            pbar.update(1)
        else:
            engine = AprioriEngine(
                min_support=min_support,
                min_confidence=min_confidence
            )

            # 构建事务矩阵
            matrix = engine.build_transaction_matrix(transactions)

            # 挖掘频繁项集
            frequent_itemsets = engine.find_frequent_itemsets(matrix)

            # 生成关联规则
            rules = engine.generate_association_rules(matrix, frequent_itemsets)
            results['association_rules'] = [
                {
                    'antecedent': list(r.antecedent),
                    'consequent': list(r.consequent),
                    'support': round(r.support, 4),
                    'confidence': round(r.confidence, 4),
                    'lift': round(r.lift, 4) if hasattr(r, 'lift') else None,
                }
                for r in rules
            ]
            pbar.update(1)

    logger.info(f"挖掘出 {len(results['association_rules'])} 条关联规则")

    # Step 6: 反模式检测
    logger.info("检测反模式...")
    with tqdm(desc="反模式检测", unit="次") as pbar:
        detector = PatternDetector()

        # 转换数据结构以适配 PatternDetector
        audit_dicts = [
            {
                "rule_id": e.rule_id,
                "department": e.department,
                "change_type": e.change_type.value if hasattr(e.change_type, 'value') else str(e.change_type),
                "timestamp": e.timestamp.isoformat(),
                "operator_id": e.operator_id,
            }
            for e in audit_entries
        ]
        issue_dicts = [
            {
                "rule_id": i.rule_id,
                "department": i.department,
                "issue_type": i.issue_type,
                "severity": i.severity.value if hasattr(i.severity, 'value') else str(i.severity),
                "timestamp": i.timestamp.isoformat(),
            }
            for i in issue_records
        ]

        # 设置审计和问题记录
        detector.set_audit_records(audit_dicts)
        detector.set_issue_records(issue_dicts)

        # 检测高频修改规则
        frequently_modified = detector.find_frequently_modified_rules(min_frequency=3)

        # 检测问题关联模式（传入 Apriori 规则）
        issue_correlated = detector.find_issue_correlated_patterns(
            rules=[
                AssociationRule(
                    antecedent=r['antecedent'],
                    consequent=r['consequent'],
                    support=r['support'],
                    confidence=r['confidence'],
                    lift=r.get('lift', 1.0)
                )
                for r in results['association_rules'][:100]  # 限制数量避免过大
            ]
        )

        # 检测部门集中度模式
        department_patterns = detector.find_department_concentrated_patterns(min_concentration=0.5)

        # 计算严重度评分
        all_patterns = []
        for pattern in frequently_modified + issue_correlated + department_patterns:
            pattern.severity_score = pattern.frequency * pattern.issue_correlation
            all_patterns.append(pattern)

        # 排序并取 Top
        all_patterns.sort(key=lambda p: p.severity_score, reverse=True)
        top_patterns = all_patterns[:20]  # 取前20

        results['patterns'] = [
            {
                'pattern_type': p.pattern_type,
                'rule_id': p.rule_id,
                'department': p.department,
                'frequency': p.frequency,
                'issue_correlation': round(p.issue_correlation, 4),
                'severity_score': round(p.severity_score, 4),
            }
            for p in top_patterns
        ]
        pbar.update(1)

    logger.info(f"检测出 {len(results['patterns'])} 个反模式")

    # Step 7: 规则变更分析
    logger.info("分析规则变更...")
    with tqdm(desc="规则变更分析", unit="次") as pbar:
        analyzer = RuleChangeAnalyzer()

        # 加载变更数据
        analyzer.load_changes(audit_dicts)

        change_dist = analyzer.change_type_distribution()
        aggressive = analyzer.detect_aggressive_changes()
        regressive = analyzer.detect_regressive_changes()
        timeline = analyzer.generate_timeline()

        results['rule_changes'] = {
            'change_type_distribution': change_dist.to_dict() if hasattr(change_dist, 'to_dict') else dict(change_dist),
            'aggressive_changes': [
                {
                    'timestamp': batch.timestamp.isoformat() if hasattr(batch.timestamp, 'isoformat') else str(batch.timestamp),
                    'rule_ids': batch.rule_ids if isinstance(batch.rule_ids, list) else list(batch.rule_ids),
                    'change_count': batch.count
                }
                for batch in aggressive if hasattr(batch, 'timestamp')
            ],
            'regressive_changes': [
                {
                    'rule_id': r.rule_id if hasattr(r, 'rule_id') else str(r),
                    'revert_count': r.days_between if hasattr(r, 'days_between') else 0
                }
                for r in regressive[:10] if hasattr(r, 'rule_id')
            ] if isinstance(regressive, list) else [],
            'timeline_sample': timeline[:50]  # 取前50条样例
        }
        pbar.update(1)

    # Step 8: 热力图数据
    logger.info("生成热力图数据...")
    heatmap = tracker.aggregate_by_rule()
    results['heatmap_data'] = {
        str(rule_id): {
            'total_issues': count,
            'by_type': {},
            'avg_severity': 0,
        }
        for rule_id, count in heatmap.items()
    }

    # Step 9: 风险评分
    logger.info("计算风险评分...")
    with tqdm(desc="风险评分", unit="次") as pbar:
        scorer = RiskScorer(w1=weights[0], w2=weights[1], w3=weights[2])

        risk_scores = scorer.score_rules(audit_dicts, issue_dicts, results.get('patterns', []))
        top_risk_rules = scorer.get_top_risk_rules(20)

        results['risk_scores'] = {
            'top_rules': [
                {
                    'rule_id': s.rule_id,
                    'department': s.department,
                    'modify_freq': s.modify_freq,
                    'issue_correlation': s.issue_correlation,
                    'severity_sum': round(s.severity_sum, 2),
                    'risk_score': round(s.risk_score, 4),
                    'evidence': s.evidence,
                }
                for s in top_risk_rules
            ],
            'weights': scorer.weights,
            'distribution': scorer.get_risk_distribution(),
        }
        pbar.update(1)

    # Step 10: 离群规则检测
    logger.info("检测离群规则...")
    with tqdm(desc="离群检测", unit="次") as pbar:
        outlier_detector = OutlierDetector(zscore_threshold=2.0, iqr_multiplier=1.5)
        outlier_detector.set_audit_records(audit_dicts)
        outlier_detector.set_issue_records(issue_dicts)
        outliers = outlier_detector.detect_all_outliers()

        results['outlier_detection'] = {
            'statistics': outlier_detector.get_statistics(),
            'outlier_rules': outlier_detector.export_outliers_json(),
            'visualization_data': outlier_detector.get_visualization_data(),
            'comparison_table': outlier_detector.get_comparison_table(),
        }
        pbar.update(1)

    logger.info(f"检测出 {sum(1 for o in outliers if o.is_outlier_any)} 个离群规则")

    # 输出 JSON 结果
    json_output_path = output_path / 'analysis_result.json'
    with open(json_output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    logger.info(f"JSON 结果已保存到: {json_output_path}")

    return results


def print_console_report(results: Dict[str, Any], lang: str = 'zh') -> None:
    """在控制台打印报告"""
    reporter = CLIReporter()
    reporter.set_language(lang)

    # 打印概览
    stats = results.get('statistics', {})
    reporter.print_header()
    reporter.print_summary(stats)

    # 打印 Top 反模式
    patterns = results.get('patterns', [])
    if patterns:
        reporter.print_top_patterns(patterns[:10])

    # 打印关联规则
    rules = results.get('association_rules', [])
    if rules:
        print("\n" + "=" * 60)
        print("关联规则 (Top 10):")
        print("=" * 60)
        for i, rule in enumerate(rules[:10], 1):
            print(f"\n[{i}] {rule['antecedent']} → {rule['consequent']}")
            print(f"    支持度: {rule['support']:.4f} | 置信度: {rule['confidence']:.4f}")
            if rule.get('lift'):
                print(f"    提升度: {rule['lift']:.4f}")

    # 打印建议
    reporter.print_recommendations(patterns[:5])

    # 打印 JSON 路径
    print("\n" + "=" * 60)
    print("完整结果已导出到: output/analysis_result.json")
    print("=" * 60)


def main() -> int:
    """主入口函数"""
    try:
        args = parse_arguments()

        # 加载配置文件（优先配置文件，CLI 参数作为覆盖）
        config = None
        if args.config:
            logger.info(f"加载配置文件: {args.config}")
            config = load_config(args.config)

        # 设置日志级别
        if args.verbose:
            logging.getLogger().setLevel(logging.DEBUG)

        logger.info("=" * 60)
        logger.info("质控规则漂移挖掘机 - 开始分析")
        logger.info("=" * 60)

        # 从配置或 CLI 参数获取参数值
        window_days = config.window_days if config else args.window_days
        min_support = config.min_support if config else args.min_support
        min_confidence = config.min_confidence if config else args.min_confidence
        output_dir = config.output_dir if config else args.output
        log_level = config.log_level if config else args.log_level
        lang = args.lang if hasattr(args, 'lang') else 'zh'

        # 初始化 i18n
        global i18n
        i18n.set_language(lang)

        # 执行分析
        weights = (
            config.weight_modify_freq if config else 0.3,
            config.weight_issue_correlation if config else 0.4,
            config.weight_severity if config else 0.3
        )
        results = run_analysis(
            audit_log_path=args.audit_log,
            issues_path=args.issues,
            window_days=window_days,
            min_support=min_support,
            min_confidence=min_confidence,
            output_dir=output_dir,
            verbose=args.verbose,
            weights=weights
        )

        # 输出报告
        if args.format in ['text', 'all']:
            print_console_report(results, lang)

        if args.format in ['json', 'all']:
            json_path = Path(args.output) / 'analysis_result.json'
            # 写入 JSON 到文件
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            # 输出纯 JSON 到 stdout（供 Node.js CLI 消费）
            print(json.dumps(results, ensure_ascii=False, indent=2))
            logger.info(f"JSON 结果已保存到: {json_path}")

        if args.format in ['html', 'all']:
            # 生成 HTML 报告
            html_exporter = HTMLExporter()
            html_path = Path(args.output) / 'qc_drift_report.html'
            # 传递 alignment_data 用于时间线可视化
            alignment_data = {
                'timeline': results.get('rule_changes', {}).get('timeline_sample', [])
            }
            html_exporter.export(results, results.get('patterns', []), alignment_data, str(html_path))
            logger.info(f"HTML 报告已保存到: {html_path}")

        if args.format in ['pdf', 'all']:
            # 生成 PDF 报告
            try:
                pdf_exporter = PDFExporter()
                if pdf_exporter.get_available():
                    pdf_path = Path(args.output) / 'qc_drift_report.pdf'
                    pdf_exporter.export(
                        results.get('statistics', {}),
                        results.get('patterns', []),
                        results,
                        str(pdf_path)
                    )
                    logger.info(f"PDF 报告已保存到: {pdf_path}")
                else:
                    logger.warning("reportlab 未安装，PDF 导出不可用。请运行: pip install reportlab")
            except Exception as e:
                logger.error(f"PDF 导出失败: {e}")

        if args.format in ['excel', 'all']:
            # 生成 Excel 报告
            try:
                excel_exporter = ExcelExporter()
                if excel_exporter.get_available():
                    excel_path = Path(args.output) / 'qc_drift_report.xlsx'
                    excel_exporter.export(
                        results.get('statistics', {}),
                        results.get('patterns', []),
                        results,
                        str(excel_path)
                    )
                    logger.info(f"Excel 报告已保存到: {excel_path}")
                else:
                    logger.warning("openpyxl 未安装，Excel 导出不可用。请运行: pip install openpyxl")
            except Exception as e:
                logger.error(f"Excel 导出失败: {e}")

        logger.info("分析完成!")
        return 0

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        return 1
    except ValueError as e:
        logger.error(f"数据格式错误: {e}")
        return 2
    except Exception as e:
        logger.error(f"分析过程出错: {e}")
        if args.verbose if 'args' in dir() else False:
            import traceback
            traceback.print_exc()
        return 3


if __name__ == '__main__':
    sys.exit(main())