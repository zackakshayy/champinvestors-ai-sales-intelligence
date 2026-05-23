"""
Layer 3 — Model Interpretability
SHAP values for global and per-prediction explanations fed into the pitch generator.
"""

import os
import json
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import shap


FEATURE_DISPLAY_NAMES = {
    "aum_managed_log": "Advisor AUM (log)",
    "years_experience": "Years of Experience",
    "engagement_score": "Engagement Score",
    "login_frequency_weekly": "Weekly Login Frequency",
    "product_views_30d": "Products Viewed (30d)",
    "conversion_rate_historical": "Historical Conversion Rate",
    "risk_profile_encoded": "Advisor Risk Preference",
    "login_recency_score": "Login Recency",
    "ytd_return_pct": "Product YTD Return (%)",
    "one_yr_return_pct": "1-Year Return (%)",
    "expense_ratio_pct": "Expense Ratio (%)",
    "risk_rating": "Product Risk Rating",
    "morningstar_rating": "Morningstar Rating",
    "sharpe_ratio": "Sharpe Ratio",
    "distribution_yield_pct": "Distribution Yield (%)",
    "category_affinity": "Category Affinity Score",
    "times_pitched": "Times Pitched (history)",
    "times_sold": "Times Sold (history)",
    "product_conversion_rate": "Product Conversion Rate",
    "risk_compatibility": "Risk Compatibility",
    "aum_x_engagement": "AUM × Engagement",
    "return_risk_ratio": "Return / Risk Ratio",
    "already_selling_flag": "Already Selling This Product",
    "star_x_sharpe": "Star Rating × Sharpe",
    "pitch_momentum": "Pitch Momentum",
}


class ModelInterpretability:
    def __init__(self, model, feature_names: List[str], sample_size: int = 200):
        self.model = model
        self.feature_names = feature_names
        self.sample_size = sample_size
        self.explainer: Optional[shap.TreeExplainer] = None
        self.shap_values: Optional[np.ndarray] = None
        self.background_data: Optional[pd.DataFrame] = None

    def fit_explainer(self, X_background: pd.DataFrame) -> None:
        sample = X_background[self.feature_names].sample(
            min(self.sample_size, len(X_background)), random_state=42
        )
        self.background_data = sample
        base_model = self.model
        if hasattr(self.model, "estimator"):
            base_model = self.model.estimator
        elif hasattr(self.model, "base_estimator"):
            base_model = self.model.base_estimator
        self.explainer = shap.TreeExplainer(base_model)

    def compute_shap_values(self, X: pd.DataFrame) -> np.ndarray:
        if self.explainer is None:
            raise RuntimeError("Call fit_explainer() first")
        X_feat = X[self.feature_names]
        raw = self.explainer.shap_values(X_feat)
        if isinstance(raw, list):
            self.shap_values = raw[1]
        else:
            self.shap_values = raw
        return self.shap_values

    def global_feature_importance(self, X: pd.DataFrame, top_n: int = 15) -> pd.DataFrame:
        sv = self.compute_shap_values(X.head(min(500, len(X))))
        mean_abs = np.abs(sv).mean(axis=0)
        df = pd.DataFrame({
            "feature": self.feature_names,
            "display_name": [FEATURE_DISPLAY_NAMES.get(f, f) for f in self.feature_names],
            "mean_abs_shap": mean_abs,
        }).sort_values("mean_abs_shap", ascending=False).head(top_n)
        df["rank"] = range(1, len(df) + 1)
        return df.reset_index(drop=True)

    def explain_prediction(
        self, X_row: pd.DataFrame, advisor_id: str, product_id: str, top_n: int = 5
    ) -> Dict:
        """Returns human-readable top SHAP drivers for a single advisor-product pair."""
        sv = self.compute_shap_values(X_row)
        row_shap = sv[0] if sv.ndim > 1 else sv

        pairs = sorted(
            zip(self.feature_names, row_shap),
            key=lambda x: abs(x[1]),
            reverse=True,
        )[:top_n]

        drivers = []
        for feat, val in pairs:
            display = FEATURE_DISPLAY_NAMES.get(feat, feat)
            raw_val = float(X_row[feat].iloc[0])
            direction = "increases" if val > 0 else "decreases"
            magnitude = abs(val)
            drivers.append({
                "feature": feat,
                "display_name": display,
                "shap_value": round(float(val), 4),
                "feature_value": round(raw_val, 4),
                "direction": direction,
                "magnitude": round(float(magnitude), 4),
                "explanation": self._natural_language_explanation(feat, raw_val, val),
            })

        return {
            "advisor_id": advisor_id,
            "product_id": product_id,
            "top_drivers": drivers,
            "expected_value": float(self.explainer.expected_value[1])
            if isinstance(self.explainer.expected_value, (list, np.ndarray))
            else float(self.explainer.expected_value),
        }

    def _natural_language_explanation(self, feature: str, value: float, shap_val: float) -> str:
        direction = "boosts" if shap_val > 0 else "reduces"
        magnitude_word = "significantly" if abs(shap_val) > 0.1 else "slightly"

        templates = {
            "ytd_return_pct": f"Strong YTD return of {value:.1f}% {direction} conversion likelihood",
            "category_affinity": f"Advisor's track record in this category {magnitude_word} {direction} the score",
            "risk_compatibility": f"Risk profile alignment of {value:.0%} {direction} the recommendation fit",
            "engagement_score": f"Advisor engagement score of {value:.0f} {direction} receptivity",
            "morningstar_rating": f"{int(value)}-star Morningstar rating {direction} advisor confidence",
            "conversion_rate_historical": f"Historical conversion rate of {value:.1%} {direction} predicted outcome",
            "already_selling_flag": f"{'Existing' if value > 0.5 else 'No existing'} position {direction} likelihood",
            "expense_ratio_pct": f"Expense ratio of {value:.2f}% {direction} the recommendation score",
            "sharpe_ratio": f"Sharpe ratio of {value:.2f} {direction} risk-adjusted appeal",
            "aum_managed_log": f"Advisor AUM tier {direction} capacity for this product",
        }
        return templates.get(feature, f"{FEATURE_DISPLAY_NAMES.get(feature, feature)} ({value:.2f}) {magnitude_word} {direction} the propensity score")

    def batch_explain(
        self,
        cross_df: pd.DataFrame,
        X: pd.DataFrame,
        scored_pairs: pd.DataFrame,
        top_n_pairs: int = 100,
    ) -> List[Dict]:
        """Explain top N highest-scoring pairs for downstream pitch generation."""
        top_pairs = scored_pairs.nlargest(top_n_pairs, "propensity_score")

        explanations = []
        for _, pair in top_pairs.iterrows():
            idx = cross_df[
                (cross_df["advisor_id"] == pair["advisor_id"]) &
                (cross_df["product_id"] == pair["product_id"])
            ].index
            if len(idx) == 0:
                continue
            X_row = X.loc[[idx[0]]]
            try:
                exp = self.explain_prediction(X_row, pair["advisor_id"], pair["product_id"])
                exp["propensity_score"] = float(pair["propensity_score"])
                explanations.append(exp)
            except Exception:
                pass

        return explanations

    def save_global_importance(self, df: pd.DataFrame, output_path: str) -> str:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df.to_csv(output_path, index=False)
        return output_path
