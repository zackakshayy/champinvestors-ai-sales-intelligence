"""
Layer 3 — Feature Engineering
Builds the final feature matrix from the normalised cross-joined table.
"""

from typing import List, Tuple
import pandas as pd
import numpy as np


NUMERIC_FEATURES = [
    "aum_managed_log",
    "years_experience",
    "engagement_score",
    "login_frequency_weekly",
    "product_views_30d",
    "conversion_rate_historical",
    "linkedin_connections",
    "risk_profile_encoded",
    "login_recency_score",
    "ytd_return_pct",
    "one_yr_return_pct",
    "three_yr_return_pct",
    "expense_ratio_pct",
    "risk_rating",
    "morningstar_rating",
    "distribution_yield_pct",
    "sharpe_ratio",
    "fund_aum_log",
    "beta",
    "min_investment_log",
    "is_etf",
    "is_alt",
    "category_affinity",
    "times_pitched",
    "times_sold",
    "product_conversion_rate",
    "risk_compatibility",
]

TARGET = "sold"


class FeatureEngineer:
    def __init__(self):
        self.feature_names: List[str] = []

    def build(self, cross_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
        df = cross_df.copy()

        # Derived interaction features
        df["aum_x_engagement"] = df["aum_managed_log"] * df["engagement_score"] / 100
        df["return_risk_ratio"] = df["ytd_return_pct"] / (df["risk_rating"].clip(lower=1))
        df["expense_return_spread"] = df["ytd_return_pct"] - df["expense_ratio_pct"] * 10
        df["pitch_momentum"] = np.log1p(df["times_pitched"])
        df["already_selling_flag"] = (df["times_sold"] > 0).astype(int)
        df["star_x_sharpe"] = df["morningstar_rating"] * df["sharpe_ratio"].clip(lower=0)
        df["yield_per_risk"] = df["distribution_yield_pct"] / df["risk_rating"].clip(lower=1)

        all_features = NUMERIC_FEATURES + [
            "aum_x_engagement", "return_risk_ratio", "expense_return_spread",
            "pitch_momentum", "already_selling_flag", "star_x_sharpe", "yield_per_risk",
        ]

        available = [f for f in all_features if f in df.columns]
        self.feature_names = available

        X = df[available].copy()
        X = X.replace([np.inf, -np.inf], np.nan)
        X = X.fillna(X.median())

        y = df[TARGET].astype(int) if TARGET in df.columns else pd.Series(dtype=int)
        return X, y

    def get_feature_names(self) -> List[str]:
        return self.feature_names

    def feature_summary(self, X: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame({
            "feature": X.columns,
            "mean": X.mean().values,
            "std": X.std().values,
            "min": X.min().values,
            "max": X.max().values,
            "null_pct": (X.isnull().mean() * 100).values,
        })
