"""
Layer 3 — Product Recommendation Model
Ranks products per advisor using propensity scores, business rules,
and a portfolio diversification constraint.
"""

from typing import Dict, List
import pandas as pd
import numpy as np


class ProductRecommendationModel:
    def __init__(self, config: Dict):
        self.top_k = config.get("top_k", 5)
        self.min_score = config.get("min_propensity_score", 0.55)
        self.diversification_factor = config.get("diversification_factor", 0.3)

    def recommend(
        self,
        scored_pairs: pd.DataFrame,
        advisors: pd.DataFrame,
        products: pd.DataFrame,
        customers: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Returns top-K product recommendations per advisor.
        scored_pairs must have: advisor_id, product_id, propensity_score
        """
        merged = (
            scored_pairs
            .merge(advisors[["advisor_id", "preferred_risk_profile", "aum_managed",
                              "primary_specialization", "state"]], on="advisor_id", how="left")
            .merge(products[["product_id", "product_name", "category", "vehicle",
                              "ytd_return_pct", "risk_rating", "morningstar_rating",
                              "expense_ratio_pct", "distribution_yield_pct", "sharpe_ratio",
                              "requires_accredited", "target_client"]], on="product_id", how="left")
        )

        # Hard-filter: accredited products only for qualified advisors
        large_aum = advisors.set_index("advisor_id")["aum_managed"]
        merged["advisor_aum"] = merged["advisor_id"].map(large_aum)
        merged = merged[
            ~(merged["requires_accredited"] == True) |
            (merged["advisor_aum"] >= 50_000_000)
        ]

        # Diversification re-ranking: penalise same category duplicates per advisor
        results = []
        for adv_id, grp in merged.groupby("advisor_id"):
            ranked = grp.sort_values("propensity_score", ascending=False)
            selected = []
            cat_counts: Dict[str, int] = {}
            for _, row in ranked.iterrows():
                cat = row["category"]
                penalty = self.diversification_factor * cat_counts.get(cat, 0)
                adj_score = row["propensity_score"] * (1 - penalty)
                selected.append({**row.to_dict(), "adjusted_score": round(adj_score, 4)})
                cat_counts[cat] = cat_counts.get(cat, 0) + 1
                if len(selected) >= self.top_k * 2:
                    break

            top = sorted(selected, key=lambda x: x["adjusted_score"], reverse=True)[: self.top_k]
            for rank, rec in enumerate(top, 1):
                rec["recommendation_rank"] = rank
                rec["recommendation_rationale"] = self._build_rationale(rec)
                results.append(rec)

        reco_df = pd.DataFrame(results)
        if reco_df.empty:
            return reco_df

        keep_cols = [
            "advisor_id", "product_id", "product_name", "category", "vehicle",
            "propensity_score", "adjusted_score", "recommendation_rank",
            "ytd_return_pct", "risk_rating", "morningstar_rating", "expense_ratio_pct",
            "distribution_yield_pct", "sharpe_ratio", "recommendation_rationale",
        ]
        available = [c for c in keep_cols if c in reco_df.columns]
        return reco_df[available].reset_index(drop=True)

    def _build_rationale(self, rec: Dict) -> str:
        parts = []
        if rec.get("propensity_score", 0) > 0.75:
            parts.append("strong historical conversion signal")
        if rec.get("morningstar_rating", 0) >= 4:
            parts.append(f"{int(rec['morningstar_rating'])}-star Morningstar rating")
        if rec.get("ytd_return_pct", 0) > 15:
            parts.append(f"leading YTD return of {rec['ytd_return_pct']:.1f}%")
        if rec.get("sharpe_ratio", 0) > 1.5:
            parts.append(f"attractive risk-adjusted return (Sharpe {rec['sharpe_ratio']:.2f})")
        if rec.get("distribution_yield_pct", 0) > 3:
            parts.append(f"income yield of {rec['distribution_yield_pct']:.1f}%")
        if rec.get("expense_ratio_pct", 1) < 0.20:
            parts.append("low-cost structure")
        return "; ".join(parts) if parts else "model-driven propensity signal"

    def summary_table(self, reco_df: pd.DataFrame, top_n_advisors: int = 20) -> pd.DataFrame:
        """Returns recommendation summary for top N advisors by avg adjusted_score."""
        if reco_df.empty:
            return pd.DataFrame()
        avg_score = (
            reco_df.groupby("advisor_id")["adjusted_score"].mean()
            .nlargest(top_n_advisors)
            .reset_index()
        )
        top_ids = avg_score["advisor_id"].tolist()
        filtered = reco_df[reco_df["advisor_id"].isin(top_ids)]
        pivot = filtered[filtered["recommendation_rank"] == 1][
            ["advisor_id", "product_name", "adjusted_score", "recommendation_rationale"]
        ].rename(columns={"adjusted_score": "top_product_score"})
        return pivot.merge(avg_score, on="advisor_id").sort_values("adjusted_score", ascending=False)
