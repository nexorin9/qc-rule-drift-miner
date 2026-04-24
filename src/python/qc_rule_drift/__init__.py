"""
质控规则漂移挖掘机 - Python 数据适配层
分析质控系统审计日志，挖掘规则漂移反模式
"""

__version__ = "0.1.0"
__author__ = "ChaosForge"

from .audit_log_parser import AuditLogParser, AuditLogEntry
from .issue_tracker import IssueTracker, IssueRecord
from .time_aligner import TimeAligner, AlignedRecord
from .config import Config
from .apriori_engine import AprioriEngine, AssociationRule
from .pattern_detector import PatternDetector, DriftPattern
from .rule_change_analyzer import RuleChangeAnalyzer, RuleChange, ChangeTypeDistribution
from .cli_reporter import CLIReporter, Colors
from .html_exporter import HTMLExporter, HTMLConfig
from .i18n import I18n, t, get_translation, init_i18n
from .logging_config import setup_logging, get_logger
from .risk_scorer import RiskScorer, RiskScore
from .outlier_detector import OutlierDetector, OutlierRecord, OutlierStatistics
from .pdf_exporter import PDFExporter, PDFConfig
from .excel_exporter import ExcelExporter, ExcelConfig

__all__ = [
    "AuditLogParser",
    "AuditLogEntry",
    "IssueTracker",
    "IssueRecord",
    "TimeAligner",
    "AlignedRecord",
    "Config",
    "AprioriEngine",
    "AssociationRule",
    "PatternDetector",
    "DriftPattern",
    "RuleChangeAnalyzer",
    "RuleChange",
    "ChangeTypeDistribution",
    "CLIReporter",
    "Colors",
    "HTMLExporter",
    "HTMLConfig",
    "I18n",
    "t",
    "get_translation",
    "init_i18n",
    "setup_logging",
    "get_logger",
    "RiskScorer",
    "RiskScore",
    "OutlierDetector",
    "OutlierRecord",
    "OutlierStatistics",
    "PDFExporter",
    "PDFConfig",
    "ExcelExporter",
    "ExcelConfig",
]