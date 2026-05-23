"""
Layer 5 — Pilot Deployment Simulator
Simulates 10 sales reps working through AI-generated pitches over 30 days.
"""

import random
from datetime import datetime, timedelta
from typing import Dict, List

import numpy as np
import pandas as pd


SALES_REP_NAMES = [
    "Marcus Johnson", "Priya Patel", "Derek Williamson", "Sarah Chen",
    "James O'Brien", "Rachel Kim", "Tyler Brooks", "Amanda Rodriguez",
    "Kevin Walsh", "Natalie Okonkwo",
]

TERRITORIES = ["East", "Midwest", "South", "West", "Central"]


class PilotRunner:
    def __init__(self, config: Dict):
        self.n_reps = config.get("sales_reps_count", 10)
        self.sim_days = config.get("simulation_days", 30)
        self.interactions_per_day = config.get("interactions_per_day", 5)
        self.reps = self._create_reps()
        self.activity_log: List[Dict] = []

    def _create_reps(self) -> List[Dict]:
        reps = []
        for i in range(self.n_reps):
            reps.append({
                "rep_id": f"REP-{str(i+1).zfill(3)}",
                "rep_name": SALES_REP_NAMES[i % len(SALES_REP_NAMES)],
                "territory": TERRITORIES[i % len(TERRITORIES)],
                "tenure_months": int(np.random.uniform(6, 84)),
                "quota_monthly": int(np.random.uniform(8, 20)),
                "ai_adoption_score": round(np.random.beta(4, 2), 2),
            })
        return reps

    def run_simulation(
        self,
        pitches: List[Dict],
        feedback_handler,
    ) -> pd.DataFrame:
        if not pitches:
            return pd.DataFrame()

        start_date = datetime.now() - timedelta(days=self.sim_days)
        pitch_pool = [p for p in pitches if p.get("pitch_id")]

        for day_offset in range(self.sim_days):
            current_date = start_date + timedelta(days=day_offset)
            if current_date.weekday() >= 5:
                continue

            for rep in self.reps:
                daily_count = max(1, int(np.random.poisson(
                    self.interactions_per_day * rep["ai_adoption_score"]
                )))
                daily_pitches = random.sample(pitch_pool, min(daily_count, len(pitch_pool)))

                for pitch in daily_pitches:
                    prop_score = float(pitch.get("propensity_score", 0.4))
                    sent = random.random() < rep["ai_adoption_score"]
                    if not sent:
                        outcome = "Skipped"
                        converted = False
                    else:
                        converted = random.random() < (prop_score * 0.85)
                        outcome = "Converted" if converted else (
                            "Interested" if random.random() < 0.3 else "No Response"
                        )

                    self.activity_log.append({
                        "date": current_date.strftime("%Y-%m-%d"),
                        "rep_id": rep["rep_id"],
                        "rep_name": rep["rep_name"],
                        "territory": rep["territory"],
                        "pitch_id": pitch["pitch_id"],
                        "advisor_id": pitch["advisor_id"],
                        "product_id": pitch.get("product_id"),
                        "product_name": pitch.get("product_name"),
                        "propensity_score": prop_score,
                        "pitch_sent": int(sent),
                        "outcome": outcome,
                        "converted": int(converted),
                        "ai_adoption_score": rep["ai_adoption_score"],
                    })

                    if sent:
                        thumbs = 1 if converted else (1 if random.random() < 0.35 else 0)
                        feedback_handler.capture(
                            pitch_id=pitch["pitch_id"],
                            advisor_id=pitch["advisor_id"],
                            product_id=pitch.get("product_id", ""),
                            rep_id=rep["rep_id"],
                            thumbs=thumbs,
                            score=random.randint(3, 5) if thumbs == 1 else random.randint(1, 3),
                        )

        return pd.DataFrame(self.activity_log)

    def pilot_summary(self, activity_df: pd.DataFrame) -> Dict:
        if activity_df.empty:
            return {}

        sent = activity_df[activity_df["pitch_sent"] == 1]
        converted = activity_df[activity_df["converted"] == 1]

        rep_stats = (
            activity_df.groupby(["rep_id", "rep_name", "territory"])
            .agg(
                pitches_sent=("pitch_sent", "sum"),
                conversions=("converted", "sum"),
                avg_propensity=("propensity_score", "mean"),
            )
            .reset_index()
        )
        rep_stats["conversion_rate"] = (
            rep_stats["conversions"] / rep_stats["pitches_sent"].clip(lower=1)
        ).round(3)

        return {
            "pilot_duration_days": self.sim_days,
            "n_reps": self.n_reps,
            "total_activities": len(activity_df),
            "pitches_sent": int(sent.shape[0]),
            "total_conversions": int(converted.shape[0]),
            "overall_conversion_rate": round(float(activity_df["converted"].mean()), 3),
            "ai_pitch_conversion_rate": round(float(sent["converted"].mean()), 3),
            "avg_propensity_of_converts": round(float(converted["propensity_score"].mean()), 3) if len(converted) > 0 else 0,
            "top_rep": rep_stats.sort_values("conversions", ascending=False).iloc[0].to_dict() if len(rep_stats) > 0 else {},
            "rep_performance": rep_stats.to_dict("records"),
            "product_conversion_rates": (
                activity_df[activity_df["pitch_sent"] == 1]
                .groupby("product_name")["converted"]
                .mean()
                .nlargest(5)
                .round(3)
                .to_dict()
            ),
        }
