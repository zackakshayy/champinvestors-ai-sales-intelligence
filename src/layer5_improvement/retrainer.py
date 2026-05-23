"""
Layer 5 — Model & Prompt Retraining / Refinement
Incorporates feedback into new training batches and refines prompt templates.
"""

from typing import Dict, List
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split


class ModelRetrainer:
    def __init__(self):
        self.retrain_count = 0

    def prepare_retrain_dataset(
        self,
        original_cross_df: pd.DataFrame,
        feedback_df: pd.DataFrame,
        weight_multiplier: float = 3.0,
    ) -> pd.DataFrame:
        """
        Augments training data with feedback-derived labels.
        Feedback records are upweighted to reinforce recent signal.
        """
        if feedback_df.empty:
            return original_cross_df

        feedback_labels = feedback_df[["advisor_id", "product_id", "thumbs"]].rename(
            columns={"thumbs": "sold"}
        )
        feedback_labels["sample_weight"] = weight_multiplier

        merged = original_cross_df.copy()
        if "sample_weight" not in merged.columns:
            merged["sample_weight"] = 1.0

        augmented = pd.concat([merged, feedback_labels], ignore_index=True)
        augmented = augmented.drop_duplicates(subset=["advisor_id", "product_id"], keep="last")
        return augmented

    def get_train_val_test_split(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        val_size: float = 0.15,
        test_size: float = 0.15,
        stratify: bool = True,
    ):
        strat = y if stratify else None
        X_temp, X_test, y_temp, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=strat
        )
        val_relative = val_size / (1 - test_size)
        strat2 = y_temp if stratify else None
        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp, test_size=val_relative, random_state=42, stratify=strat2
        )
        return X_train, X_val, X_test, y_train, y_val, y_test

    def compute_data_drift(
        self,
        baseline_df: pd.DataFrame,
        current_df: pd.DataFrame,
        numeric_cols: List[str],
    ) -> Dict:
        drift_report = {}
        for col in numeric_cols:
            if col not in baseline_df.columns or col not in current_df.columns:
                continue
            b = baseline_df[col].dropna()
            c = current_df[col].dropna()
            from scipy.stats import ks_2samp
            stat, pval = ks_2samp(b, c)
            drift_report[col] = {
                "ks_statistic": round(float(stat), 4),
                "p_value": round(float(pval), 4),
                "drift_detected": pval < 0.05,
                "baseline_mean": round(float(b.mean()), 4),
                "current_mean": round(float(c.mean()), 4),
            }
        drifted = [k for k, v in drift_report.items() if v["drift_detected"]]
        return {
            "features_checked": len(numeric_cols),
            "features_drifted": len(drifted),
            "drifted_features": drifted,
            "drift_detected": len(drifted) > 0,
            "details": drift_report,
        }

    def refine_prompt_weights(
        self, current_weights: Dict[str, float], shap_quality: Dict
    ) -> Dict[str, float]:
        """Adjusts feature emphasis in prompt templates based on SHAP quality analysis."""
        new_weights = current_weights.copy()
        effectiveness = shap_quality.get("feature_effectiveness", {})
        for feat, stats in effectiveness.items():
            if feat in new_weights:
                delta = (stats["avg_thumbs_when_top_driver"] - 0.5) * 0.1
                new_weights[feat] = round(np.clip(new_weights[feat] + delta, 0.1, 2.0), 3)
        return new_weights

    def retrain_summary(self, old_metrics: Dict, new_metrics: Dict) -> Dict:
        self.retrain_count += 1
        delta_auc = new_metrics.get("roc_auc", 0) - old_metrics.get("roc_auc", 0)
        delta_ap = new_metrics.get("average_precision", 0) - old_metrics.get("average_precision", 0)
        return {
            "retrain_number": self.retrain_count,
            "roc_auc_before": old_metrics.get("roc_auc"),
            "roc_auc_after": new_metrics.get("roc_auc"),
            "roc_auc_delta": round(delta_auc, 4),
            "avg_precision_delta": round(delta_ap, 4),
            "improved": delta_auc > 0,
        }
