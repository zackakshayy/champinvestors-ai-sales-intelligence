"""
Layer 4 — Prompt Templates
Persona-aware templates for each Financial Advisor archetype.
"""

from typing import Dict

SYSTEM_PROMPT = """You are an expert sales strategist at ChampInvestors LLP, helping
sales representatives craft highly personalized, compliance-friendly pitches for
financial advisors. You use quantitative model insights (SHAP values) to ground
every recommendation in evidence. Tone: professional, concise, data-driven.
Never make specific return guarantees. Always include a risk disclosure cue."""

ADVISOR_PERSONA_DESCRIPTIONS = {
    "Retirement Planning": "focused on long-term income, capital preservation, and sequence-of-returns risk",
    "Wealth Management": "oriented toward total return, tax efficiency, and multi-generational wealth",
    "Estate Planning": "prioritising legacy, low-volatility assets, and tax-advantaged structures",
    "Tax-Efficient Investing": "highly sensitive to after-tax returns, expense ratios, and turnover",
    "Institutional Investing": "data-driven, focused on benchmarks, Sharpe ratios, and factor exposures",
    "Alternative Assets": "comfortable with illiquidity premium and non-correlated return streams",
    "ESG / Sustainable Investing": "values-aligned, seeking ESG ratings alongside financial performance",
    "High-Net-Worth Clients": "serving accredited investors with access to private markets",
    "Business Owner Planning": "balancing business and personal wealth, concentrated equity exposure",
    "Insurance & Annuities": "income-focused, protective overlays, and guaranteed benefit structures",
}

PITCH_TEMPLATES: Dict[str, str] = {
    "standard": """
Write a personalized sales pitch email for a ChampInvestors sales rep to send to a financial advisor.

ADVISOR PROFILE:
- Name: {advisor_name}
- Firm: {advisor_firm}
- Primary Specialization: {specialization}
- AUM Managed: {aum}
- Years of Experience: {years_experience}
- Location: {location}
- Engagement Score: {engagement_score}/100

PRODUCT BEING PITCHED:
- Name: {product_name}
- Category: {category}
- YTD Return: {ytd_return}%
- 1-Year Return: {one_yr_return}%
- Expense Ratio: {expense_ratio}%
- Risk Rating: {risk_rating}/5
- Morningstar Rating: {morningstar_stars} stars
- Distribution Yield: {distribution_yield}%
- Sharpe Ratio: {sharpe_ratio}

MODEL INSIGHTS (Top SHAP drivers for this recommendation):
{shap_drivers}

PROPENSITY SCORE: {propensity_score:.1%} likelihood of conversion

PERSONA CONTEXT: This advisor is {persona_description}.

Write a compelling 3-paragraph email:
1. Opening: Reference a specific pain point or opportunity relevant to their specialization
2. Product case: Lead with the 2-3 strongest SHAP-driven data points
3. Call to action: Suggest a 20-minute call with a specific value proposition

Subject line: Generate a compelling subject line.
Keep it under 250 words. Professional but warm tone.
""",

    "follow_up": """
Write a follow-up message to a financial advisor who previously showed interest but hasn't converted.

ADVISOR: {advisor_name} at {advisor_firm}
PRODUCT: {product_name}
PREVIOUS INTERACTION: {previous_outcome} ({days_ago} days ago)
UPDATED MODEL SCORE: {propensity_score:.1%}
NEW ANGLE: {new_angle}

Write a concise 2-paragraph follow-up. Reference the prior conversation.
Introduce one new data point or market development. Suggest a next step.
Under 150 words.
""",

    "high_conviction": """
Write a HIGH-CONVICTION pitch for a financial advisor with a propensity score above 75%.

ADVISOR: {advisor_name}, {firm}, {specialization} specialist
PRODUCT: {product_name} ({category})
KEY METRICS: YTD {ytd_return}%, Sharpe {sharpe_ratio}, {morningstar_stars}★ Morningstar
TOP SHAP SIGNAL: {top_shap_signal}

This is your strongest lead. Open boldly with the top data signal.
Make a clear business case. Include a specific dollar impact example.
Under 200 words. Subject line required.
""",
}


def build_shap_narrative(shap_drivers: list) -> str:
    lines = []
    for d in shap_drivers[:4]:
        sign = "+" if d["shap_value"] > 0 else ""
        lines.append(
            f"• {d['display_name']}: {d['explanation']} (SHAP: {sign}{d['shap_value']:.3f})"
        )
    return "\n".join(lines)


def select_template(propensity_score: float, previous_outcome: str = None) -> str:
    if previous_outcome in ["Interested - Follow-up", "Under Review"]:
        return "follow_up"
    if propensity_score >= 0.75:
        return "high_conviction"
    return "standard"
