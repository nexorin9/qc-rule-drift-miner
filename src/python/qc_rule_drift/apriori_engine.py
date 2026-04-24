"""
Apriori 关联规则挖掘引擎
使用 mlxtend 库实现 Apriori 算法，挖掘「规则修改 → 问题增加」关联
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np
import logging

# 获取 logger
logger = logging.getLogger("qc_rule_drift")

try:
    from mlxtend.preprocessing import TransactionEncoder
    from mlxtend.frequent_patterns import apriori, association_rules
    MLXTEND_AVAILABLE = True
except ImportError:
    MLXTEND_AVAILABLE = False

try:
    from scipy import sparse
    from scipy.sparse import csr_matrix, csc_matrix
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False


@dataclass
class AssociationRule:
    """关联规则"""
    antecedent: List[str]
    consequent: List[str]
    support: float
    confidence: float
    lift: float
    leverage: float = 0.0
    conviction: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "antecedent": list(self.antecedent),
            "consequent": list(self.consequent),
            "support": round(self.support, 4),
            "confidence": round(self.confidence, 4),
            "lift": round(self.lift, 4),
            "leverage": round(self.leverage, 4),
            "conviction": round(self.conviction, 4),
        }

    @property
    def antecedent_str(self) -> str:
        return " + ".join(sorted(self.antecedent))

    @property
    def consequent_str(self) -> str:
        return " + ".join(sorted(self.consequent))


class AprioriEngine:
    """Apriori 关联规则挖掘引擎"""

    def __init__(
        self,
        min_support: float = 0.05,
        min_confidence: float = 0.5,
        min_lift: float = 1.0
    ):
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.min_lift = min_lift
        self._frequent_itemsets: List[Dict[str, Any]] = []
        self._rules: List[AssociationRule] = []
        self._transaction_matrix: Optional[pd.DataFrame] = None
        self._feature_columns: List[str] = []

    def is_available(self) -> bool:
        """检查 mlxtend 是否可用"""
        return MLXTEND_AVAILABLE

    def build_transaction_matrix(
        self,
        aligned_data: List[Dict[str, Any]]
    ) -> pd.DataFrame:
        """
        从对齐数据构造事务矩阵

        每行 = 一次规则修改事件
        列 = 问题类型、规则类型、部门、时间特征
        """
        logger.debug(f"开始构建事务矩阵，数据量: {len(aligned_data)}")

        # 支持传入 List[List[str]] 格式的事务列表
        if aligned_data and isinstance(aligned_data[0], list):
            transactions = aligned_data
            # 编码事务矩阵
            te = TransactionEncoder()
            te_array = te.fit(transactions).transform(transactions)
            self._transaction_matrix = pd.DataFrame(te_array, columns=te.columns_)
            self._feature_columns = list(te.columns_)
            logger.info(f"事务矩阵构建完成，形状: {self._transaction_matrix.shape}")
            return self._transaction_matrix

        if not aligned_data:
            raise ValueError("aligned_data is empty")

        # 构建事务列表
        transactions = []
        for record in aligned_data:
            transaction = []

            # 添加规则特征
            rule_id = record.get("rule_id", "")
            change_type = record.get("change_type", "")
            department = record.get("department", "unknown")

            transaction.append(f"rule:{rule_id}")
            transaction.append(f"change:{change_type}")
            transaction.append(f"dept:{department}")

            # 添加时间特征
            weekday = record.get("weekday", 0)
            transaction.append(f"weekday:{weekday}")

            # 添加问题特征
            issues_in_window = record.get("issues_in_window", 0)
            if issues_in_window > 0:
                transaction.append("has_issues")
                issue_types = record.get("issue_types", [])
                for it in issue_types:
                    transaction.append(f"issue_type:{it}")

                severities = record.get("severities", [])
                for sev in severities:
                    transaction.append(f"severity:{sev}")

            transactions.append(transaction)

        # 编码事务矩阵
        te = TransactionEncoder()
        te_array = te.fit(transactions).transform(transactions)
        self._transaction_matrix = pd.DataFrame(te_array, columns=te.columns_)
        self._feature_columns = list(te.columns_)

        logger.info(f"事务矩阵构建完成，形状: {self._transaction_matrix.shape}")
        return self._transaction_matrix

    def _to_sparse(self, df: pd.DataFrame) -> csr_matrix:
        """将 DataFrame 转换为稀疏矩阵以提升性能"""
        return csr_matrix(df.values)

    def _filter_low_frequency_columns(
        self,
        df: pd.DataFrame,
        min_support: float
    ) -> pd.DataFrame:
        """预过滤低频列，减少候选项集数量"""
        col_sums = df.sum()
        min_count = max(1, int(min_support * len(df)))
        kept_cols = col_sums[col_sums >= min_count].index.tolist()
        return df[kept_cols]

    def mine(
        self,
        transaction_matrix: Optional[pd.DataFrame] = None
    ) -> List[AssociationRule]:
        """执行 Apriori 挖掘（支持大数据集性能优化）"""
        logger.debug("开始 Apriori 挖掘...")

        if not MLXTEND_AVAILABLE:
            raise RuntimeError("mlxtend is not installed. Run: pip install mlxtend")

        df = transaction_matrix if transaction_matrix is not None else self._transaction_matrix
        if df is None or df.empty:
            raise ValueError("Transaction matrix is empty. Call build_transaction_matrix first.")

        # 大数据集性能优化：预过滤低频列
        LARGE_DATASET_THRESHOLD = 10000
        if len(df) > LARGE_DATASET_THRESHOLD and SCIPY_AVAILABLE:
            logger.info(f"检测到大数据集 ({len(df)} 行)，执行预过滤优化...")
            df = self._filter_low_frequency_columns(df, self.min_support)
            logger.info(f"预过滤后列数: {len(df.columns)}")

        # 挖掘频繁项集
        logger.debug(f"开始挖掘频繁项集 (min_support={self.min_support})")
        frequent_itemsets = apriori(
            df,
            min_support=self.min_support,
            use_colnames=True
        )

        self._frequent_itemsets = frequent_itemsets.to_dict("records")
        logger.debug(f"频繁项集挖掘完成，共 {len(self._frequent_itemsets)} 个")

        # 生成关联规则
        logger.debug(f"开始生成关联规则 (min_confidence={self.min_confidence})")
        rules_df = association_rules(
            frequent_itemsets,
            metric="confidence",
            min_threshold=self.min_confidence
        )

        if rules_df.empty:
            logger.info("未发现满足条件的关联规则")
            return []

        # 过滤 lift
        rules_df = rules_df[rules_df["lift"] >= self.min_lift]

        logger.info(f"过滤后剩余 {len(rules_df)} 条关联规则 (lift >= {self.min_lift})")

        # 转换为 AssociationRule 对象
        self._rules = []
        for _, row in rules_df.iterrows():
            rule = AssociationRule(
                antecedent=list(row["antecedents"]),
                consequent=list(row["consequents"]),
                support=float(row["support"]),
                confidence=float(row["confidence"]),
                lift=float(row["lift"]),
                leverage=float(row["leverage"]) if "leverage" in row else 0.0,
                conviction=float(row["conviction"]) if "conviction" in row else 0.0,
            )
            self._rules.append(rule)

        return self._rules

    def benchmark(
        self,
        aligned_data: List[Dict[str, Any]],
        iterations: int = 3
    ) -> Dict[str, float]:
        """
        性能基准测试

        Args:
            aligned_data: 对齐数据
            iterations: 测试迭代次数

        Returns:
            性能指标字典，包含平均耗时、标准差等
        """
        import time
        from statistics import mean, stdev

        times = []
        for i in range(iterations):
            # 重新构建事务矩阵
            matrix = self.build_transaction_matrix(aligned_data)

            start = time.time()
            self.mine(matrix)
            elapsed = time.time() - start
            times.append(elapsed)
            logger.debug(f"Benchmark iteration {i+1}/{iterations}: {elapsed:.3f}s")

        avg_time = mean(times)
        std_time = stdev(times) if len(times) > 1 else 0.0

        return {
            "avg_time": round(avg_time, 3),
            "min_time": round(min(times), 3),
            "max_time": round(max(times), 3),
            "std_dev": round(std_time, 3),
            "iterations": iterations,
            "data_size": len(aligned_data),
        }

    def find_frequent_itemsets(
        self,
        transaction_matrix: Optional[pd.DataFrame] = None
    ) -> List[Dict[str, Any]]:
        """挖掘频繁项集"""
        if not MLXTEND_AVAILABLE:
            raise RuntimeError("mlxtend is not installed. Run: pip install mlxtend")

        df = transaction_matrix if transaction_matrix is not None else self._transaction_matrix
        if df is None or df.empty:
            raise ValueError("Transaction matrix is empty. Call build_transaction_matrix first.")

        frequent_itemsets = apriori(
            df,
            min_support=self.min_support,
            use_colnames=True
        )

        self._frequent_itemsets = frequent_itemsets.to_dict("records")
        return self._frequent_itemsets

    def generate_association_rules(
        self,
        transaction_matrix: Optional[pd.DataFrame] = None,
        frequent_itemsets: Optional[List[Dict[str, Any]]] = None
    ) -> List[AssociationRule]:
        """生成关联规则"""
        if not MLXTEND_AVAILABLE:
            raise RuntimeError("mlxtend is not installed. Run: pip install mlxtend")

        df = transaction_matrix if transaction_matrix is not None else self._transaction_matrix
        if df is None or df.empty:
            raise ValueError("Transaction matrix is empty")

        # 如果没有传入 frequent_itemsets，则重新挖掘
        if frequent_itemsets is None or len(frequent_itemsets) == 0:
            frequent_itemsets = self.find_frequent_itemsets(df)

        if not frequent_itemsets:
            return []

        # 重建 DataFrame 以生成规则
        frequent_df = pd.DataFrame(frequent_itemsets)
        if 'itemsets' not in frequent_df.columns:
            return []

        # 生成关联规则
        rules_df = association_rules(
            frequent_df,
            metric="confidence",
            min_threshold=self.min_confidence
        )

        if rules_df.empty:
            return []

        # 过滤 lift
        rules_df = rules_df[rules_df["lift"] >= self.min_lift]

        # 转换为 AssociationRule 对象
        self._rules = []
        for _, row in rules_df.iterrows():
            rule = AssociationRule(
                antecedent=list(row["antecedents"]),
                consequent=list(row["consequents"]),
                support=float(row["support"]),
                confidence=float(row["confidence"]),
                lift=float(row["lift"]),
                leverage=float(row["leverage"]) if "leverage" in row else 0.0,
                conviction=float(row["conviction"]) if "conviction" in row else 0.0,
            )
            self._rules.append(rule)

        return self._rules

    def get_rules_by_consequent(self, consequent: str) -> List[AssociationRule]:
        """获取指定后件的规则"""
        return [
            r for r in self._rules
            if consequent in r.consequent
        ]

    def get_rules_by_antecedent(self, antecedent: str) -> List[AssociationRule]:
        """获取指定前件的规则"""
        return [
            r for r in self._rules
            if antecedent in r.antecedent
        ]

    def get_issue_correlation_rules(self) -> List[AssociationRule]:
        """获取问题关联规则（consequent 包含 has_issues 或 issue_type）"""
        return [
            r for r in self._rules
            if any("issue" in item for item in r.consequent)
        ]

    def sort_rules(self, by: str = "lift", descending: bool = True) -> List[AssociationRule]:
        """按指定字段排序规则"""
        if by == "support":
            sorted_rules = sorted(self._rules, key=lambda r: r.support, reverse=descending)
        elif by == "confidence":
            sorted_rules = sorted(self._rules, key=lambda r: r.confidence, reverse=descending)
        elif by == "leverage":
            sorted_rules = sorted(self._rules, key=lambda r: r.leverage, reverse=descending)
        else:  # lift
            sorted_rules = sorted(self._rules, key=lambda r: r.lift, reverse=descending)
        return sorted_rules

    def get_top_rules(self, n: int = 10, by: str = "lift") -> List[AssociationRule]:
        """获取 Top N 规则"""
        return self.sort_rules(by=by, descending=True)[:n]

    def get_statistics(self) -> Dict[str, Any]:
        """获取挖掘统计信息"""
        if not self._rules:
            return {
                "total_rules": 0,
                "frequent_itemsets_count": len(self._frequent_itemsets),
                "issue_correlation_rules": 0,
            }

        issue_rules = self.get_issue_correlation_rules()
        return {
            "total_rules": len(self._rules),
            "frequent_itemsets_count": len(self._frequent_itemsets),
            "issue_correlation_rules": len(issue_rules),
            "avg_support": np.mean([r.support for r in self._rules]),
            "avg_confidence": np.mean([r.confidence for r in self._rules]),
            "avg_lift": np.mean([r.lift for r in self._rules]),
            "max_lift": max(r.lift for r in self._rules),
        }

    def export_rules_json(self) -> List[Dict[str, Any]]:
        """导出规则为 JSON 格式"""
        return [rule.to_dict() for rule in self._rules]