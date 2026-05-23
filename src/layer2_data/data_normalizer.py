"""
Layer 2 — Data Normalizer
Applies unified schema, cleans raw data, and joins sources
into the master advisor-product feature table used by Layer 3.
"""

from typing import Dict, Tuple
import pandas as pd
import numpy as np
import os


class DataNormalizer:
    UNIFIED_ADVISOR_SCHEMA = {
        "advisor_id": str,
        "firm": str,
        "state": str,
        "territory": str,
        "years_experience": float,
        "aum_managed": float,
        "num_clients": float,
        "engagement_score": float,
        "login_frequency_weekly": float,
        "product_views_30d": float,
        "last_login_days_ago": float,
        "avg_deal_size": float,
        "conversion_rate_historical": float,
        "preferred_risk_profile": str,
        "linkedin_connections": float,
    }

    UNIFIED_PRODUCT_SCHEMA = {
        "product_id": str,
        "product_name": str,
        "category": str,
        "vehicle": str,
        "fund_aum_usd": float,
        "expense_ratio_pct": float,
        "min_investment_usd": float,
        "ytd_return_pct": float,
        "one_yr_return_pct": float,
        "three_yr_return_pct": float,
        "risk_rating": float,
        "morningstar_rating": float,
        "distribution_yield_pct": float,
        "sharpe_ratio": float,
        "beta": float,
        "requires_accredited": bool,
        "sales_load_pct": float,
    }

    RISK_PROFILE_MAP = {
        "Conservative": 1,
        "Moderate-Conservative": 2,
        "Moderate": 3,
        "Moderate-Aggressive": 4,
        "Aggressive": 5,
    }

    def __init__(self):
        self.advisor_means: Dict = {}
        self.advisor_stds: Dict = {}

    def normalize_advisors(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["aum_managed_log"] = np.log10(out["aum_managed"].clip(lower=1e5))
        out["deal_size_log"] = np.log10(out["avg_deal_size"].clip(lower=1e3))
        out["risk_profile_encoded"] = out["preferred_risk_profile"].map(self.RISK_PROFILE_MAP).fillna(3)
        out["login_recency_score"] = 1 / (1 + out["last_login_days_ago"].clip(lower=0))
        out["aum_managed"] = out["aum_managed"].clip(lower=1e5)
        out["engagement_score"] = out["engagement_score"].clip(0, 100)
        num_cols = ["aum_managed_log", "years_experience", "engagement_score",
                    "login_frequency_weekly", "product_views_30d", "conversion_rate_historical",
                    "linkedin_connections", "num_clients"]
        for col in num_cols:
            if col in out.columns:
                out[col] = out[col].fillna(out[col].median())

        territory_dummies = pd.get_dummies(out["territory"], prefix="territory")
        out = pd.concat([out, territory_dummies], axis=1)
        return out

    def normalize_products(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        out["fund_aum_log"] = np.log10(out["fund_aum_usd"].clip(lower=1e6))
        out["is_etf"] = (out["vehicle"] == "ETF").astype(int)
        out["is_alt"] = (out["vehicle"].isin(["Interval Fund", "Structured Product"])).astype(int)
        out["min_investment_log"] = np.log10(out["min_investment_usd"].replace(0, 100).clip(lower=100))
        out["ytd_return_pct"] = out["ytd_return_pct"].clip(-30, 60)
        out["sharpe_ratio"] = out["sharpe_ratio"].clip(-1, 4)

        category_dummies = pd.get_dummies(out["category"], prefix="cat")
        out = pd.concat([out, category_dummies], axis=1)
        return out

    def build_interaction_features(
        self,
        advisors: pd.DataFrame,
        products: pd.DataFrame,
        sales_history: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Creates the cross-joined advisor × product feature table
        used for propensity model training and scoring.
        """
        # Historical affinity: how often advisor pitched this product category
        adv_cat_aff = (
            sales_history.merge(products[["product_id", "category"]], on="product_id", how="left")
            .groupby(["advisor_id", "category"])
            .agg(pitched_count=("sold", "count"), sold_count=("sold", "sum"))
            .reset_index()
        )
        adv_cat_aff["category_affinity"] = (
            adv_cat_aff["sold_count"] / adv_cat_aff["pitched_count"].clip(lower=1)
        )

        adv_prod_history = (
            sales_history.groupby(["advisor_id", "product_id"])
            .agg(
                times_pitched=("sold", "count"),
                times_sold=("sold", "sum"),
                avg_deal_value=("deal_value_usd", "mean"),
                last_pitch_date=("pitch_date", "max"),
            )
            .reset_index()
        )
        adv_prod_history["product_conversion_rate"] = (
            adv_prod_history["times_sold"] / adv_prod_history["times_pitched"].clip(lower=1)
        )

        # Cross join to get all advisor × product pairs
        adv_slim = advisors[[
            "advisor_id", "aum_managed_log", "years_experience", "engagement_score",
            "login_frequency_weekly", "product_views_30d", "conversion_rate_historical",
            "risk_profile_encoded", "login_recency_score", "linkedin_connections",
        ]].copy()

        prod_slim = products[[
            "product_id", "category", "ytd_return_pct", "expense_ratio_pct",
            "risk_rating", "morningstar_rating", "distribution_yield_pct",
            "sharpe_ratio", "fund_aum_log", "is_etf", "is_alt",
            "min_investment_log", "beta", "one_yr_return_pct", "three_yr_return_pct",
        ]].copy()

        adv_slim["_key"] = 1
        prod_slim["_key"] = 1
        cross = adv_slim.merge(prod_slim, on="_key").drop("_key", axis=1)

        # Join category affinity
        cross = cross.merge(
            adv_cat_aff[["advisor_id", "category", "category_affinity"]],
            on=["advisor_id", "category"], how="left"
        )
        cross["category_affinity"] = cross["category_affinity"].fillna(0.0)

        # Join product-level history
        cross = cross.merge(
            adv_prod_history[["advisor_id", "product_id", "times_pitched",
                               "times_sold", "product_conversion_rate", "avg_deal_value"]],
            on=["advisor_id", "product_id"], how="left"
        )
        cross["times_pitched"] = cross["times_pitched"].fillna(0)
        cross["times_sold"] = cross["times_sold"].fillna(0)
        cross["product_conversion_rate"] = cross["product_conversion_rate"].fillna(0.0)
        cross["avg_deal_value"] = cross["avg_deal_value"].fillna(0.0)

        # Risk compatibility signal
        cross["risk_compatibility"] = (
            1 - abs(cross["risk_profile_encoded"] - cross["risk_rating"]) / 4.0
        )

        # Outcome label from sales history (latest outcome per pair)
        latest_outcomes = (
            sales_history.sort_values("pitch_date")
            .groupby(["advisor_id", "product_id"])
            .last()[["sold"]]
            .reset_index()
        )
        cross = cross.merge(latest_outcomes, on=["advisor_id", "product_id"], how="left")
        cross["sold"] = cross["sold"].fillna(0).astype(int)

        return cross

    def save(self, df: pd.DataFrame, path: str, name: str) -> str:
        os.makedirs(path, exist_ok=True)
        fp = os.path.join(path, f"{name}.csv")
        df.to_csv(fp, index=False)
        return fp
