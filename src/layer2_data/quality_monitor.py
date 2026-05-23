"""
Layer 2 — Real-time Data Quality Monitor
Validates datasets against business rules and schema contracts.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import pandas as pd
import numpy as np


@dataclass
class QualityCheck:
    name: str
    passed: bool
    details: str
    severity: str = "ERROR"  # ERROR | WARNING | INFO


class DataQualityMonitor:
    """Runs schema, completeness, range, and business-rule checks on ingested data."""

    ADVISOR_RULES = {
        "aum_managed": (1_000, 3_000_000_000),
        "years_experience": (0, 50),
        "engagement_score": (0, 100),
        "conversion_rate_historical": (0.0, 1.0),
        "num_clients": (0, 5000),
    }

    PRODUCT_RULES = {
        "expense_ratio_pct": (0.0, 5.0),
        "ytd_return_pct": (-50.0, 200.0),
        "risk_rating": (1, 5),
        "morningstar_rating": (1, 5),
        "sharpe_ratio": (-5.0, 10.0),
    }

    def run_advisor_checks(self, df: pd.DataFrame) -> List[QualityCheck]:
        checks = []
        checks.append(self._check_null_rate(df, "advisor_id", max_pct=0.0))
        checks.append(self._check_unique(df, "advisor_id"))
        checks.append(self._check_null_rate(df, "aum_managed", max_pct=0.01))
        for col, (lo, hi) in self.ADVISOR_RULES.items():
            if col in df.columns:
                checks.append(self._check_range(df, col, lo, hi))
        checks.append(self._check_email_format(df, "email"))
        checks.append(QualityCheck(
            name="advisor_count",
            passed=len(df) >= 100,
            details=f"{len(df)} advisors loaded",
            severity="WARNING",
        ))
        return checks

    def run_product_checks(self, df: pd.DataFrame) -> List[QualityCheck]:
        checks = []
        checks.append(self._check_null_rate(df, "product_id", max_pct=0.0))
        checks.append(self._check_unique(df, "product_id"))
        for col, (lo, hi) in self.PRODUCT_RULES.items():
            if col in df.columns:
                checks.append(self._check_range(df, col, lo, hi))
        checks.append(QualityCheck(
            name="high_expense_ratio_alert",
            passed=not ((df["expense_ratio_pct"] > 2.0).any()),
            details=f"{(df['expense_ratio_pct'] > 2.0).sum()} products exceed 2% expense ratio",
            severity="WARNING",
        ))
        return checks

    def run_sales_history_checks(self, df: pd.DataFrame, advisors_df: pd.DataFrame, products_df: pd.DataFrame) -> List[QualityCheck]:
        checks = []
        checks.append(self._check_null_rate(df, "interaction_id", max_pct=0.0))
        checks.append(self._check_unique(df, "interaction_id"))
        valid_adv = set(advisors_df["advisor_id"])
        valid_prod = set(products_df["product_id"])
        orphan_adv = (~df["advisor_id"].isin(valid_adv)).sum()
        orphan_prod = (~df["product_id"].isin(valid_prod)).sum()
        checks.append(QualityCheck(
            name="referential_integrity_advisors",
            passed=orphan_adv == 0,
            details=f"{orphan_adv} rows reference unknown advisor_id",
        ))
        checks.append(QualityCheck(
            name="referential_integrity_products",
            passed=orphan_prod == 0,
            details=f"{orphan_prod} rows reference unknown product_id",
        ))
        neg_deal = (df["deal_value_usd"] < 0).sum()
        checks.append(QualityCheck(
            name="negative_deal_values",
            passed=neg_deal == 0,
            details=f"{neg_deal} rows have negative deal_value_usd",
        ))
        checks.append(QualityCheck(
            name="sold_label_valid",
            passed=df["sold"].isin([0, 1]).all(),
            details="sold column should be binary 0/1",
        ))
        cr = df["sold"].mean()
        checks.append(QualityCheck(
            name="conversion_rate_sanity",
            passed=0.02 <= cr <= 0.55,
            details=f"Overall conversion rate = {cr:.1%} (expected 2–55%)",
            severity="WARNING",
        ))
        return checks

    # ─── Private helpers ────────────────────────
    def _check_null_rate(self, df: pd.DataFrame, col: str, max_pct: float) -> QualityCheck:
        pct = df[col].isnull().mean() if col in df.columns else 1.0
        return QualityCheck(
            name=f"null_rate_{col}",
            passed=pct <= max_pct,
            details=f"{pct:.1%} null in '{col}' (max allowed {max_pct:.1%})",
        )

    def _check_unique(self, df: pd.DataFrame, col: str) -> QualityCheck:
        dup = df[col].duplicated().sum() if col in df.columns else 0
        return QualityCheck(
            name=f"uniqueness_{col}",
            passed=dup == 0,
            details=f"{dup} duplicate values in '{col}'",
        )

    def _check_range(self, df: pd.DataFrame, col: str, lo: float, hi: float) -> QualityCheck:
        oob = ((df[col] < lo) | (df[col] > hi)).sum()
        return QualityCheck(
            name=f"range_{col}",
            passed=oob == 0,
            details=f"{oob} values outside [{lo}, {hi}] in '{col}'",
            severity="WARNING",
        )

    def _check_email_format(self, df: pd.DataFrame, col: str) -> QualityCheck:
        if col not in df.columns:
            return QualityCheck(name=f"format_{col}", passed=True, details="Column absent")
        bad = (~df[col].str.contains("@", na=False)).sum()
        return QualityCheck(
            name=f"email_format_{col}",
            passed=bad == 0,
            details=f"{bad} rows have invalid email format",
            severity="WARNING",
        )

    def report(self, checks: List[QualityCheck]) -> Dict:
        errors = [c for c in checks if not c.passed and c.severity == "ERROR"]
        warnings = [c for c in checks if not c.passed and c.severity == "WARNING"]
        return {
            "total_checks": len(checks),
            "passed": sum(1 for c in checks if c.passed),
            "errors": len(errors),
            "warnings": len(warnings),
            "error_details": [{"check": c.name, "msg": c.details} for c in errors],
            "warning_details": [{"check": c.name, "msg": c.details} for c in warnings],
            "status": "PASS" if len(errors) == 0 else "FAIL",
        }
