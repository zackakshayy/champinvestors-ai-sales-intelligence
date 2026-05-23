"""
Layer 4 — Sales Pitch LLM Generation Engine
Uses SHAP/LIME explanations + advisor persona to generate personalised pitches.
Falls back to deterministic templates when use_mock=True.
"""

import os
import json
import hashlib
import random
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd

from .prompt_templates import (
    SYSTEM_PROMPT, PITCH_TEMPLATES, ADVISOR_PERSONA_DESCRIPTIONS,
    build_shap_narrative, select_template,
)


class PitchGenerator:
    def __init__(self, config: Dict):
        self.cfg = config
        self.use_mock = config.get("use_mock", True)
        self.model_id = config.get("model", "claude-sonnet-4-6")
        self.max_tokens = config.get("max_tokens", 800)
        self.temperature = config.get("temperature", 0.7)
        self._client = None
        self.pitches_generated = 0

        if not self.use_mock:
            self._init_client()

    def _init_client(self):
        try:
            import anthropic
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not set — falling back to mock mode")
            self._client = anthropic.Anthropic(api_key=api_key)
        except Exception as e:
            print(f"  [WARN] LLM client init failed: {e}. Switching to mock mode.")
            self.use_mock = True

    def generate_pitch(
        self,
        advisor: pd.Series,
        product: pd.Series,
        shap_explanation: Dict,
        propensity_score: float,
        previous_outcome: Optional[str] = None,
    ) -> Dict:
        template_key = select_template(propensity_score, previous_outcome)
        shap_narrative = build_shap_narrative(shap_explanation.get("top_drivers", []))
        persona_desc = ADVISOR_PERSONA_DESCRIPTIONS.get(
            advisor.get("primary_specialization", ""), "focused on client financial outcomes"
        )

        pitch_vars = {
            "advisor_name": advisor.get("advisor_name", ""),
            "advisor_firm": advisor.get("firm", ""),
            "specialization": advisor.get("primary_specialization", ""),
            "aum": self._fmt_aum(advisor.get("aum_managed", 0)),
            "years_experience": int(advisor.get("years_experience", 10)),
            "location": f"{advisor.get('city', '')}, {advisor.get('state', '')}",
            "engagement_score": round(float(advisor.get("engagement_score", 50)), 1),
            "product_name": product.get("product_name", ""),
            "category": product.get("category", ""),
            "ytd_return": product.get("ytd_return_pct", 0),
            "one_yr_return": product.get("one_yr_return_pct", 0),
            "expense_ratio": product.get("expense_ratio_pct", 0),
            "risk_rating": int(product.get("risk_rating", 3)),
            "morningstar_stars": int(product.get("morningstar_rating", 3)),
            "distribution_yield": product.get("distribution_yield_pct", 0),
            "sharpe_ratio": round(float(product.get("sharpe_ratio", 1)), 2),
            "shap_drivers": shap_narrative,
            "propensity_score": propensity_score,
            "persona_description": persona_desc,
            "firm": advisor.get("firm", ""),
            "previous_outcome": previous_outcome or "Initial Contact",
            "days_ago": random.randint(7, 30),
            "new_angle": self._pick_new_angle(product),
            "top_shap_signal": (shap_explanation.get("top_drivers") or [{}])[0].get("explanation", "strong model signal"),
        }

        prompt = PITCH_TEMPLATES[template_key].format(**pitch_vars)

        if self.use_mock:
            pitch_text, subject = self._mock_generate(pitch_vars, template_key)
        else:
            pitch_text, subject = self._llm_generate(prompt)

        self.pitches_generated += 1

        return {
            "pitch_id": self._make_id(advisor.get("advisor_id", ""), product.get("product_id", "")),
            "advisor_id": advisor.get("advisor_id"),
            "product_id": product.get("product_id"),
            "advisor_name": advisor.get("advisor_name"),
            "advisor_firm": advisor.get("firm"),
            "product_name": product.get("product_name"),
            "propensity_score": round(propensity_score, 4),
            "template_used": template_key,
            "subject_line": subject,
            "pitch_body": pitch_text,
            "shap_narrative": shap_narrative,
            "persona": advisor.get("primary_specialization"),
            "generated_at": datetime.utcnow().isoformat(),
            "model_used": "mock" if self.use_mock else self.model_id,
            "channel": "email",
        }

    def _llm_generate(self, prompt: str):
        response = self._client.messages.create(
            model=self.model_id,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()
        lines = text.split("\n")
        subject = ""
        body_lines = []
        for line in lines:
            if line.lower().startswith("subject"):
                subject = line.split(":", 1)[-1].strip()
            else:
                body_lines.append(line)
        return "\n".join(body_lines).strip(), subject

    def _mock_generate(self, v: Dict, template_key: str):
        """Deterministic mock pitch for POC / CI use without API key."""
        subjects = {
            "high_conviction": f"[ChampInvestors] {v['product_name']} — Top Opportunity for Your {v['specialization']} Clients",
            "follow_up": f"Re: {v['product_name']} — One More Data Point Worth Sharing",
            "standard": f"{v['product_name']}: A Fit for Your {v['specialization']} Practice",
        }
        subject = subjects.get(template_key, subjects["standard"])

        body = f"""Hi {v['advisor_name'].split()[0]},

I'm reaching out from ChampInvestors because our AI-driven model flagged a strong alignment between your practice at {v['advisor_firm']} and our {v['product_name']}.

Given your focus on {v['specialization'].lower()} and {self._fmt_aum(v.get('aum', 0) or 0)} in AUM, the numbers are compelling: {v['product_name']} delivered {v['ytd_return']:.1f}% YTD with a Sharpe ratio of {v['sharpe_ratio']}, a {v['morningstar_stars']}-star Morningstar rating, and an expense ratio of just {v['expense_ratio']:.2f}%. {v['shap_drivers'].split(chr(10))[0] if v['shap_drivers'] else ''}

Our model gives this pairing a {v['propensity_score']:.0%} conversion probability based on your historical activity. I'd love to walk you through the product brief in a 20-minute call — your clients at the {v['risk_rating']}/5 risk tier would likely find this a natural addition.

Would Thursday or Friday at 2pm ET work?

Best regards,
ChampInvestors Institutional Sales

Risk Disclosure: Past performance is not indicative of future results. Investments involve risk, including possible loss of principal."""

        return body, subject

    def batch_generate(
        self,
        recommendations: pd.DataFrame,
        advisors: pd.DataFrame,
        products: pd.DataFrame,
        explanations: List[Dict],
    ) -> List[Dict]:
        adv_map = advisors.set_index("advisor_id").to_dict("index")
        prod_map = products.set_index("product_id").to_dict("index")
        exp_map = {(e["advisor_id"], e["product_id"]): e for e in explanations}

        pitches = []
        top_recos = recommendations[recommendations["recommendation_rank"] == 1]

        for _, row in top_recos.iterrows():
            adv = adv_map.get(row["advisor_id"], {})
            prod = prod_map.get(row["product_id"], {})
            shap_exp = exp_map.get((row["advisor_id"], row["product_id"]), {"top_drivers": []})

            if not adv or not prod:
                continue

            adv_series = pd.Series(adv)
            prod_series = pd.Series(prod)
            adv_series["advisor_id"] = row["advisor_id"]
            prod_series["product_id"] = row["product_id"]

            pitch = self.generate_pitch(
                adv_series, prod_series, shap_exp, float(row.get("adjusted_score", 0.5))
            )
            pitches.append(pitch)

        return pitches

    def save_pitches(self, pitches: List[Dict], output_dir: str) -> str:
        os.makedirs(output_dir, exist_ok=True)
        df = pd.DataFrame(pitches)
        path = os.path.join(output_dir, f"pitches_{datetime.now().strftime('%Y%m%d_%H%M')}.csv")
        df.to_csv(path, index=False)

        json_path = os.path.join(output_dir, f"pitches_{datetime.now().strftime('%Y%m%d_%H%M')}.json")
        with open(json_path, "w") as f:
            json.dump(pitches, f, indent=2, default=str)

        return path

    def _fmt_aum(self, val) -> str:
        try:
            v = float(val)
        except (TypeError, ValueError):
            return "$?"
        if v >= 1e9:
            return f"${v/1e9:.1f}B"
        return f"${v/1e6:.0f}M"

    def _pick_new_angle(self, product: pd.Series) -> str:
        angles = [
            f"recent Fed commentary favouring duration extension",
            f"updated Morningstar analysis lifting the fund to {int(product.get('morningstar_rating', 3)+1) if product.get('morningstar_rating', 3) < 5 else 5} stars",
            f"Q3 earnings beat raising conviction on the equity sleeve",
            f"new distribution increase of {round(float(product.get('distribution_yield_pct', 3))*1.05, 2):.2f}%",
        ]
        return random.choice(angles)

    def _make_id(self, advisor_id: str, product_id: str) -> str:
        raw = f"{advisor_id}-{product_id}-{datetime.utcnow().isoformat()}"
        return "PITCH-" + hashlib.md5(raw.encode()).hexdigest()[:10].upper()
