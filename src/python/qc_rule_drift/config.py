"""
配置管理模块
支持 YAML/JSON 配置文件和命令行参数
"""

import os
import json
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from pathlib import Path


@dataclass
class Config:
    """分析配置类"""

    # 时间窗口配置
    window_days: int = 7  # 规则修改后多少天内的算关联问题

    # Apriori 挖掘参数
    min_support: float = 0.05  # 最小支持度
    min_confidence: float = 0.5  # 最小置信度
    min_threshold: float = 0.5  # 最小阈值

    # 风险评分权重
    weight_modify_freq: float = 0.3
    weight_issue_correlation: float = 0.4
    weight_severity: float = 0.3

    # 输出配置
    output_dir: str = "output"
    log_level: str = "INFO"
    log_file: str = "logs/qc-drift-miner.log"

    # 数据格式配置
    date_format: str = "%Y-%m-%d %H:%M:%S"
    csv_encoding: str = "utf-8"

    # 异常检测配置
    outlier_z_threshold: float = 2.5
    outlier_iqr_multiplier: float = 1.5

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """从字典创建配置"""
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})

    @classmethod
    def from_json(cls, path: str) -> "Config":
        """从 JSON 文件加载配置"""
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)

    @classmethod
    def from_yaml(cls, path: str) -> "Config":
        """从 YAML 文件加载配置（需要 PyYAML）"""
        try:
            import yaml
        except ImportError:
            raise ImportError("PyYAML is required for YAML config loading. Install with: pip install pyyaml")

        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls.from_dict(data)

    @classmethod
    def from_file(cls, path: str) -> "Config":
        """根据文件扩展名自动加载"""
        path = Path(path)

        # Handle example files like config.example.yaml or config.yaml.example
        # Check if filename contains 'example' and has yaml/json suffix
        name_lower = path.name.lower()
        if 'example' in name_lower:
            # Try to detect format from suffix chain
            if name_lower.endswith('.yaml.example') or name_lower.endswith('.yml.example'):
                return cls.from_yaml(str(path))
            elif name_lower.endswith('.json.example'):
                return cls.from_json(str(path))
            # Fallback: try yaml if it ends with .yaml or .yml
            elif name_lower.endswith('.yaml') or name_lower.endswith('.yml'):
                return cls.from_yaml(str(path))
            elif name_lower.endswith('.json'):
                return cls.from_json(str(path))

        # Normal case
        suffix = path.suffix.lower()
        if suffix in [".yaml", ".yml"]:
            return cls.from_yaml(str(path))
        elif suffix == ".json":
            return cls.from_json(str(path))
        else:
            raise ValueError(f"Unsupported config file format: {path.suffix}")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "window_days": self.window_days,
            "min_support": self.min_support,
            "min_confidence": self.min_confidence,
            "min_threshold": self.min_threshold,
            "weight_modify_freq": self.weight_modify_freq,
            "weight_issue_correlation": self.weight_issue_correlation,
            "weight_severity": self.weight_severity,
            "output_dir": self.output_dir,
            "log_level": self.log_level,
            "log_file": self.log_file,
            "date_format": self.date_format,
            "csv_encoding": self.csv_encoding,
            "outlier_z_threshold": self.outlier_z_threshold,
            "outlier_iqr_multiplier": self.outlier_iqr_multiplier,
        }

    def save(self, path: str) -> None:
        """保存配置到文件"""
        path = Path(path)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)

    def ensure_output_dirs(self) -> None:
        """确保输出目录存在"""
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        log_dir = Path(self.log_file).parent
        if str(log_dir) != ".":
            log_dir.mkdir(parents=True, exist_ok=True)


def load_config(config_path: Optional[str] = None) -> Config:
    """加载配置（优先文件，其次默认）"""
    if config_path and Path(config_path).exists():
        return Config.from_file(config_path)
    return Config()
