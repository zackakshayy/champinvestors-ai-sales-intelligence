"""
Layer 3 — Model Performance Metrics & Reporting
"""

import json
import os
from datetime import datetime
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.metrics import (
    roc_auc_score, average_precision_score,
    precision_recall_curve, roc_curve,
)


class ModelMetricsReporter:
    def __init__(self, model_name: str = "PropensityModel"):
        self.model_name = model_name
        self.run_history: List[Dict] = []

    def compute_full_report(
        self,
        y_true: pd.Series,
        y_proba: np.ndarray,
        y_pred: np.ndarray,
        split: str = "test",
        cv_metrics: Dict = None,
    ) -> Dict:
        roc_auc = roc_auc_score(y_true, y_proba)
        ap = average_precision_score(y_true, y_proba)
        tp = int(((y_pred == 1) & (y_true == 1)).sum())
        fp = int(((y_pred == 1) & (y_true == 0)).sum())
        tn = int(((y_pred == 0) & (y_true == 0)).sum())
        fn = int(((y_pred == 0) & (y_true == 1)).sum())
        precision = tp / max(tp + fp, 1)
        recall = tp / max(tp + fn, 1)
        f1 = 2 * precision * recall / max(precision + recall, 1e-9)

        lift_1 = self._lift_at_k(y_true, y_proba, k=0.10)
        lift_2 = self._lift_at_k(y_true, y_proba, k=0.20)

        report = {
            "model_name": self.model_name,
            "evaluated_at": datetime.utcnow().isoformat(),
            "split": split,
            "sample_size": int(len(y_true)),
            "positive_rate": round(float(y_true.mean()), 4),
            "roc_auc": round(roc_auc, 4),
            "average_precision": round(ap, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "lift_top_10pct": round(lift_1, 2),
            "lift_top_20pct": round(lift_2, 2),
            "confusion_matrix": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
        }
        if cv_metrics:
            report["cross_validation"] = cv_metrics

        self.run_history.append(report)
        return report

    def _lift_at_k(self, y_true: pd.Series, y_proba: np.ndarray, k: float) -> float:
        n_top = max(1, int(len(y_true) * k))
        top_idx = np.argsort(y_proba)[::-1][:n_top]
        top_positive_rate = y_true.iloc[top_idx].mean()
        overall_rate = y_true.mean()
        return top_positive_rate / max(overall_rate, 1e-9)

    def print_report(self, report: Dict) -> None:
        from rich.table import Table
        from rich.console import Console
        console = Console()
        t = Table(title=f"Model Performance: {report['model_name']}", show_header=True)
        t.add_column("Metric", style="cyan")
        t.add_column("Value", style="green")
        metrics = ["roc_auc", "average_precision", "precision", "recall", "f1_score",
                   "lift_top_10pct", "lift_top_20pct"]
        for m in metrics:
            if m in report:
                t.add_row(m.replace("_", " ").title(), str(report[m]))
        console.print(t)

    def save_report(self, report: Dict, output_dir: str) -> str:
        os.makedirs(output_dir, exist_ok=True)
        fname = f"model_metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        path = os.path.join(output_dir, fname)
        with open(path, "w") as f:
            json.dump(report, f, indent=2)
        return path

    def score_distribution(self, y_proba: np.ndarray) -> Dict:
        return {
            "mean": round(float(np.mean(y_proba)), 4),
            "std": round(float(np.std(y_proba)), 4),
            "p10": round(float(np.percentile(y_proba, 10)), 4),
            "p25": round(float(np.percentile(y_proba, 25)), 4),
            "p50": round(float(np.percentile(y_proba, 50)), 4),
            "p75": round(float(np.percentile(y_proba, 75)), 4),
            "p90": round(float(np.percentile(y_proba, 90)), 4),
            "high_confidence_pct": round(float((y_proba > 0.70).mean() * 100), 2),
        }
