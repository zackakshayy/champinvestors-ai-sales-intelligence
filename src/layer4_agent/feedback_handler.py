"""
Layer 4 — Feedback Capture Mechanism
Collects thumbs-up/down and qualitative feedback from sales reps.
"""

import os
import json
import random
from datetime import datetime
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


FEEDBACK_REASONS_POSITIVE = [
    "Well-tailored to the advisor's client base",
    "Data points were highly relevant",
    "Subject line drove immediate open",
    "Advisor requested follow-up materials",
    "Matches advisor's current allocation gaps",
    "Timely — advisor was actively seeking this category",
]

FEEDBACK_REASONS_NEGATIVE = [
    "Advisor already holds a competing product",
    "Minimum investment too high for this client base",
    "Advisor prefers different fund family",
    "Risk level doesn't match client profiles",
    "Pitch felt generic, lacked personalisation",
    "Wrong timing — advisor in blackout period",
]


class FeedbackHandler:
    def __init__(self, capture_rate: float = 0.85):
        self.capture_rate = capture_rate
        self._feedback_store: List[Dict] = []

    def capture(
        self,
        pitch_id: str,
        advisor_id: str,
        product_id: str,
        rep_id: str,
        thumbs: int,  # 1 = up, 0 = down
        score: int,   # 1-5 Likert scale
        comment: Optional[str] = None,
    ) -> Dict:
        if random.random() > self.capture_rate:
            return {"captured": False, "pitch_id": pitch_id}

        entry = {
            "feedback_id": f"FB-{len(self._feedback_store)+1:05d}",
            "pitch_id": pitch_id,
            "advisor_id": advisor_id,
            "product_id": product_id,
            "rep_id": rep_id,
            "thumbs": thumbs,
            "score": score,
            "comment": comment or self._auto_comment(thumbs),
            "captured_at": datetime.utcnow().isoformat(),
        }
        self._feedback_store.append(entry)
        return {"captured": True, **entry}

    def simulate_feedback_for_pitches(self, pitches: List[Dict]) -> List[Dict]:
        """Simulate realistic feedback for each generated pitch."""
        results = []
        for p in pitches:
            prop_score = float(p.get("propensity_score", 0.5))
            p_positive = min(0.85, prop_score * 1.4)
            thumbs = 1 if random.random() < p_positive else 0
            score = self._sample_score(thumbs)

            fb = self.capture(
                pitch_id=p["pitch_id"],
                advisor_id=p["advisor_id"],
                product_id=p["product_id"],
                rep_id=p.get("sales_rep_id", f"REP-{random.randint(1,50):03d}"),
                thumbs=thumbs,
                score=score,
            )
            results.append(fb)
        return results

    def aggregate_feedback(self) -> Dict:
        if not self._feedback_store:
            return {}
        df = pd.DataFrame(self._feedback_store)
        captured = df[df.get("captured", True) if "captured" in df.columns else slice(None)]
        return {
            "total_feedback": len(captured),
            "thumbs_up_rate": round(float(captured["thumbs"].mean()), 3),
            "avg_score": round(float(captured["score"].mean()), 2),
            "score_dist": captured["score"].value_counts().to_dict(),
            "top_positive_comments": captured[captured["thumbs"] == 1]["comment"].value_counts().head(3).index.tolist(),
            "top_negative_comments": captured[captured["thumbs"] == 0]["comment"].value_counts().head(3).index.tolist(),
        }

    def get_low_quality_pitches(self, min_score: int = 2) -> List[str]:
        """Returns pitch_ids flagged for retraining."""
        return [
            f["pitch_id"] for f in self._feedback_store
            if f.get("score", 5) <= min_score and f.get("thumbs", 1) == 0
        ]

    def to_dataframe(self) -> pd.DataFrame:
        if not self._feedback_store:
            return pd.DataFrame()
        return pd.DataFrame(self._feedback_store)

    def save(self, output_dir: str) -> str:
        os.makedirs(output_dir, exist_ok=True)
        df = self.to_dataframe()
        path = os.path.join(output_dir, f"feedback_{datetime.now().strftime('%Y%m%d_%H%M')}.csv")
        if not df.empty:
            df.to_csv(path, index=False)
        return path

    def _sample_score(self, thumbs: int) -> int:
        if thumbs == 1:
            return random.choices([3, 4, 4, 5, 5], weights=[5, 25, 30, 25, 15])[0]
        return random.choices([1, 1, 2, 2, 3], weights=[20, 25, 30, 15, 10])[0]

    def _auto_comment(self, thumbs: int) -> str:
        pool = FEEDBACK_REASONS_POSITIVE if thumbs == 1 else FEEDBACK_REASONS_NEGATIVE
        return random.choice(pool)
