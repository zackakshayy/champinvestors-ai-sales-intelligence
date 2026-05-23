"""
Layer 3 — Propensity-to-Sell Model
XGBoost binary classifier: predicts P(advisor sells product).
"""

import os
import json
from typing import Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.metrics import (
    roc_auc_score, average_precision_score,
    classification_report, confusion_matrix,
)
from sklearn.calibration import CalibratedClassifierCV
import xgboost as xgb


class PropensityModel:
    def __init__(self, config: Dict):
        self.cfg = config
        self.model: Optional[xgb.XGBClassifier] = None
        self.calibrated_model = None
        self.feature_names: List[str] = []
        self.threshold: float = 0.50
        self.metrics: Dict = {}
        self._is_trained = False

    def build(self) -> xgb.XGBClassifier:
        params = {
            "n_estimators": self.cfg.get("n_estimators", 300),
            "max_depth": self.cfg.get("max_depth", 6),
            "learning_rate": self.cfg.get("learning_rate", 0.05),
            "subsample": self.cfg.get("subsample", 0.8),
            "colsample_bytree": self.cfg.get("colsample_bytree", 0.8),
            "min_child_weight": 3,
            "gamma": 0.1,
            "reg_alpha": 0.1,
            "reg_lambda": 1.0,
            "scale_pos_weight": 4,  # handles class imbalance (~18% positive rate)
            "eval_metric": "auc",
            "use_label_encoder": False,
            "random_state": 42,
            "verbosity": 0,
        }
        self.model = xgb.XGBClassifier(**params)
        return self.model

    def train(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series,
    ) -> Dict:
        self.feature_names = list(X_train.columns)
        if self.model is None:
            self.build()

        self.model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            verbose=False,
        )

        # Platt scaling calibration
        self.calibrated_model = CalibratedClassifierCV(
            self.model, method="sigmoid", cv="prefit"
        )
        self.calibrated_model.fit(X_val, y_val)

        self.threshold = self._find_optimal_threshold(X_val, y_val)
        self.metrics = self._compute_metrics(X_val, y_val, label="validation")
        self._is_trained = True
        return self.metrics

    def cross_validate(self, X: pd.DataFrame, y: pd.Series, n_folds: int = 5) -> Dict:
        if self.model is None:
            self.build()
        skf = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=42)
        cv_results = cross_validate(
            self.model, X, y,
            cv=skf,
            scoring=["roc_auc", "average_precision"],
            return_train_score=True,
        )
        return {
            "cv_roc_auc_mean": float(cv_results["test_roc_auc"].mean()),
            "cv_roc_auc_std": float(cv_results["test_roc_auc"].std()),
            "cv_ap_mean": float(cv_results["test_average_precision"].mean()),
            "cv_ap_std": float(cv_results["test_average_precision"].std()),
            "cv_train_roc_auc_mean": float(cv_results["train_roc_auc"].mean()),
        }

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        model = self.calibrated_model if self.calibrated_model else self.model
        return model.predict_proba(X[self.feature_names])[:, 1]

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return (self.predict_proba(X) >= self.threshold).astype(int)

    def score_all_pairs(
        self,
        cross_df: pd.DataFrame,
        X: pd.DataFrame,
    ) -> pd.DataFrame:
        """Attach propensity score to every advisor-product pair."""
        result = cross_df[["advisor_id", "product_id"]].copy()
        result["propensity_score"] = self.predict_proba(X)
        result["propensity_label"] = (result["propensity_score"] >= self.threshold).astype(int)
        result["propensity_tier"] = pd.cut(
            result["propensity_score"],
            bins=[0, 0.3, 0.55, 0.75, 1.01],
            labels=["Low", "Medium", "High", "Very High"],
        )
        return result

    def _find_optimal_threshold(self, X_val: pd.DataFrame, y_val: pd.Series) -> float:
        proba = self.predict_proba(X_val) if self._model_ready() else np.zeros(len(y_val))
        thresholds = np.arange(0.30, 0.75, 0.025)
        best_f1, best_t = 0.0, 0.50
        for t in thresholds:
            preds = (proba >= t).astype(int)
            tp = ((preds == 1) & (y_val == 1)).sum()
            fp = ((preds == 1) & (y_val == 0)).sum()
            fn = ((preds == 0) & (y_val == 1)).sum()
            prec = tp / max(tp + fp, 1)
            rec = tp / max(tp + fn, 1)
            f1 = 2 * prec * rec / max(prec + rec, 1e-9)
            if f1 > best_f1:
                best_f1, best_t = f1, float(t)
        return best_t

    def _compute_metrics(self, X: pd.DataFrame, y: pd.Series, label: str) -> Dict:
        proba = self.predict_proba(X)
        preds = (proba >= self.threshold).astype(int)
        return {
            "split": label,
            "roc_auc": round(float(roc_auc_score(y, proba)), 4),
            "avg_precision": round(float(average_precision_score(y, proba)), 4),
            "optimal_threshold": self.threshold,
            "confusion_matrix": confusion_matrix(y, preds).tolist(),
            "classification_report": classification_report(y, preds, output_dict=True),
            "positive_rate": round(float(y.mean()), 4),
        }

    def _model_ready(self) -> bool:
        return self.model is not None

    def feature_importances(self) -> pd.DataFrame:
        if self.model is None:
            return pd.DataFrame()
        imp = self.model.feature_importances_
        return (
            pd.DataFrame({"feature": self.feature_names, "importance": imp})
            .sort_values("importance", ascending=False)
            .reset_index(drop=True)
        )

    def save(self, model_dir: str) -> Dict[str, str]:
        os.makedirs(model_dir, exist_ok=True)
        paths = {}
        model_path = os.path.join(model_dir, "propensity_model.joblib")
        joblib.dump(self.calibrated_model or self.model, model_path)
        paths["model"] = model_path

        meta = {
            "feature_names": self.feature_names,
            "threshold": self.threshold,
            "metrics": self.metrics,
            "model_type": "XGBoost + Platt Calibration",
        }
        meta_path = os.path.join(model_dir, "propensity_model_meta.json")
        with open(meta_path, "w") as f:
            json.dump(meta, f, indent=2, default=str)
        paths["meta"] = meta_path
        return paths

    @classmethod
    def load(cls, model_dir: str, config: Dict = None) -> "PropensityModel":
        instance = cls(config or {})
        model_path = os.path.join(model_dir, "propensity_model.joblib")
        instance.calibrated_model = joblib.load(model_path)
        meta_path = os.path.join(model_dir, "propensity_model_meta.json")
        with open(meta_path) as f:
            meta = json.load(f)
        instance.feature_names = meta["feature_names"]
        instance.threshold = meta["threshold"]
        instance.metrics = meta.get("metrics", {})
        instance._is_trained = True
        return instance
