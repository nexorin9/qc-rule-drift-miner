"""
日志配置模块
统一配置项目日志输出
"""

import logging
import sys
from pathlib import Path
from typing import Optional

# 日志格式
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 日志级别名称映射（供 CLI 使用）
LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    project_root: Optional[Path] = None
) -> logging.Logger:
    """
    配置日志系统

    Args:
        level: 日志级别 (DEBUG/INFO/WARNING/ERROR/CRITICAL)
        log_file: 日志文件路径（可选）
        project_root: 项目根目录（用于确定 logs/ 路径）

    Returns:
        配置好的 logger 实例
    """
    # 获取根 logger
    logger = logging.getLogger("qc_rule_drift")
    logger.setLevel(LOG_LEVELS.get(level.upper(), logging.INFO))

    # 清除已有 handlers
    logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(LOG_LEVELS.get(level.upper(), logging.INFO))
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    logger.addHandler(console_handler)

    # File handler（如果指定了日志文件或项目根目录）
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
        logger.addHandler(file_handler)
    elif project_root:
        # 在项目根目录下创建 logs/ 目录
        logs_dir = project_root / "logs"
        if not logs_dir.exists():
            logs_dir.mkdir(parents=True, exist_ok=True)
        log_path = logs_dir / "qc-drift-miner.log"
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "qc_rule_drift") -> logging.Logger:
    """获取指定名称的 logger"""
    return logging.getLogger(name)