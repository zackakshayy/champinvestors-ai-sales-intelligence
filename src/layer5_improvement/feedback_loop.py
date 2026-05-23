"""
Layer 5 — Feedback Loop Analyzer
Analyses collected feedback to identify retraining signals and
SHAP/prompt quality issues.
"""

from typing import Dict, List, Tuple
import pandas as pd
import numpy as np


class FeedbackLoopAnalyzer:
    def __init__(self, min_samples_for_signal: int = 10):
        self.min_samples = min_samples_for_signal

    def identify_retraining_signals(
        self,
        feedback_df: pd.DataFrame,
        scored_pairs: pd.DataFrame,
    ) -> Dict:
        if feedback_df.empty:
            return {"needs_retraining": False, "reason": "No feedback yet"}

        avg_score = feedback_df["score"].mean()
        thumbs_rate = feedback_df["thumbs"].mean()

        # High-propensity but low-feedback = model overconfident
        if scored_pairs is not None and not scored_pairs.empty:
            merged = feedback_df.merge(
                scored_pairs[["advisor_id", "product_id", "propensity_score"]],
                on=["advisor_id", "product_id"],
                how="left",
            )
            high_score_poor_feedback = merged[
                (merged["propensity_score"] > 0.70) & (merged["thumbs"] == 0)
            ]
            calibration_error = len(high_score_poor_feedback) / max(len(merged), 1)
        else:
            calibration_error = 0.0

        triggers = []
        if avg_score < 3.0:
            triggers.append(f"Low average pitch quality score: {avg_score:.2f}")
        if thumbs_rate < 0.50:
            triggers.append(f"Thumbs-up rate below 50%: {thumbs_rate:.1%}")
        if calibration_error > 0.25:
            triggers.append(f"Model calibration error: {calibration_error:.1%} high-score predictions rejected")

        return {
            "needs_retraining": len(triggers) > 0,
            "triggers": triggers,
            "avg_feedback_score": round(avg_score, 2),
            "thumbs_up_rate": round(thumbs_rate, 3),
            "calibration_error": round(calibration_error, 3),
            "feedback_sample_size": len(feedback_df),
        }

    def shap_quality_analysis(
        self,
        feedback_df: pd.DataFrame,
        explanations: List[Dict],
    ) -> Dict:
        """Identifies which SHAP features correlate with positive/negative feedback."""
        if feedback_df.empty or not explanations:
            return {}

        feature_scores: Dict[str, List[float]] = {}
        fb_map = {r["pitch_id"]: r["thumbs"] for _, r in feedback_df.iterrows()}

        for exp in explanations:
            for driver in exp.get("top_drivers", []):
                feat = driver["feature"]
                pitch_id = None
                # Match explanation to feedback via advisor+product
                matching_fb = feedback_df[
                    (feedback_df.get("advisor_id", pd.Series()) == exp["advisor_id"]) &
                    (feedback_df.get("product_id", pd.Series()) == exp["product_id"])
                ] if "advisor_id" in feedback_df.columns else pd.DataFrame()

                if not matching_fb.empty:
                    thumbs = matching_fb["thumbs"].iloc[0]
                    feature_scores.setdefault(feat, []).append(thumbs)

        if not feature_scores:
            return {"message": "Insufficient matched data for SHAP quality analysis"}

        feature_effectiveness = {
            feat: {
                "avg_thumbs_when_top_driver": round(np.mean(scores), 3),
                "sample_size": len(scores),
            }
            for feat, scores in feature_scores.items()
            if len(scores) >= 3
        }

        best = max(feature_effectiveness.items(), key=lambda x: x[1]["avg_thumbs_when_top_driver"], default=(None, {}))
        worst = min(feature_effectiveness.items(), key=lambda x: x[1]["avg_thumbs_when_top_driver"], default=(None, {}))

        return {
            "feature_effectiveness": feature_effectiveness,
            "most_effective_driver": best[0],
            "least_effective_driver": worst[0],
            "recommendation": f"Amplify '{best[0]}' in pitch templates; review '{worst[0]}' framing",
        }

    def prompt_improvement_suggestions(
        self,
        feedback_df: pd.DataFrame,
    ) -> List[str]:
        if feedback_df.empty:
            return []

        suggestions = []
        top_negative = (
            feedback_df[feedback_df["thumbs"] == 0]["comment"].value_counts().head(3).index.tolist()
            if "comment" in feedback_df.columns else []
        )
        for comment in top_negative:
            if "generic" in comment.lower():
                suggestions.append("Increase personalisation depth — reference specific advisor metrics")
            elif "competing" in comment.lower():
                suggestions.append("Add competitive differentiation angle to product brief")
            elif "minimum" in comment.lower():
                suggestions.append("Filter pitches by advisor AUM vs. product minimum investment")
            elif "risk" in comment.lower():
                suggestions.append("Tighten risk-profile matching in recommendation model")
            else:
                suggestions.append(f"Address common rejection: '{comment}'")

        avg = feedback_df["score"].mean() if "score" in feedback_df.columns else 3
        if avg < 3.5:
            suggestions.append("Consider shortening pitch body — reps prefer concise emails")

        return suggestions or ["No significant prompt improvements identified at this stage"]

    def cycle_report(
        self,
        cycle: int,
        pilot_summary: Dict,
        feedback_summary: Dict,
        retraining_signals: Dict,
        suggestions: List[str],
    ) -> Dict:
        return {
            "cycle": cycle,
            "generated_at": pd.Timestamp.utcnow().isoformat(),
            "pilot": pilot_summary,
            "feedback": feedback_summary,
            "model_health": retraining_signals,
            "prompt_improvements": suggestions,
            "recommended_action": (
                "RETRAIN_MODEL" if retraining_signals.get("needs_retraining") else "CONTINUE"
            ),
        }
