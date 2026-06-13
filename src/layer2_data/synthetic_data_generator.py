"""
Layer 2 — Synthetic Data Generator
Produces realistic-looking but entirely fabricated data for:
  - Financial Advisors (500)
  - ChampInvestors Products (52)
  - Customers / AUM data (5000)
  - Sales Interaction History (≈9000 rows)
  - LinkedIn-style Advisor Profiles (JSON)
  - Market Conditions time-series
"""

import os
import json
import random
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from faker import Faker

fake = Faker("en_US")

# ─────────────────────────────────────────────
#  Reference tables
# ─────────────────────────────────────────────
ADVISOR_FIRMS = [
    "Raymond James Financial", "Edward Jones", "LPL Financial",
    "Ameriprise Financial", "Morgan Stanley Wealth", "Merrill Lynch PWM",
    "Wells Fargo Advisors", "UBS Financial Services", "Stifel Financial",
    "Baird Financial Group", "Oppenheimer & Co", "RBC Wealth Management",
    "Janney Montgomery Scott", "Commonwealth Financial", "Cetera Advisors",
    "Cambridge Investment Research", "Securities America", "Triad Advisors",
    "Kestra Financial", "Advisor Group",
]

SPECIALIZATIONS = [
    "Retirement Planning", "Wealth Management", "Estate Planning",
    "Tax-Efficient Investing", "Institutional Investing", "Alternative Assets",
    "ESG / Sustainable Investing", "High-Net-Worth Clients",
    "Business Owner Planning", "Insurance & Annuities",
]

CERTIFICATIONS = [
    "CFP", "CFA", "ChFC", "CLU", "CPA/PFS", "RICP", "CPWA", "RMA",
    "AIF", "CIMA",
]

US_METRO_AREAS = [
    ("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"),
    ("Houston", "TX"), ("Phoenix", "AZ"), ("Philadelphia", "PA"),
    ("San Antonio", "TX"), ("San Diego", "CA"), ("Dallas", "TX"),
    ("San Jose", "CA"), ("Austin", "TX"), ("Jacksonville", "FL"),
    ("Fort Worth", "TX"), ("Columbus", "OH"), ("Charlotte", "NC"),
    ("Indianapolis", "IN"), ("San Francisco", "CA"), ("Seattle", "WA"),
    ("Denver", "CO"), ("Nashville", "TN"), ("Oklahoma City", "OK"),
    ("Portland", "OR"), ("Las Vegas", "NV"), ("Memphis", "TN"),
    ("Boston", "MA"), ("Atlanta", "GA"), ("Miami", "FL"), ("Raleigh", "NC"),
    ("Minneapolis", "MN"), ("Tampa", "FL"),
]

PRODUCT_CATEGORIES = [
    "US Large Cap Equity", "US Small Cap Equity", "International Equity",
    "Emerging Market Equity", "Fixed Income", "Municipal Bonds",
    "High Yield Bonds", "Real Estate", "Infrastructure",
    "Multi-Asset Income", "Alternatives", "Structured Notes",
    "Target Date", "ESG Equity", "Covered Call Strategy",
]

CHAMP_PRODUCT_NAMES = [
    ("ChampCore S&P 500 Index", "US Large Cap Equity"),
    ("ChampGrowth Large Cap Fund", "US Large Cap Equity"),
    ("ChampValue Dividend Equity", "US Large Cap Equity"),
    ("ChampSmall Cap Opportunities", "US Small Cap Equity"),
    ("ChampMid Cap Select", "US Small Cap Equity"),
    ("ChampGlobal Equity Leaders", "International Equity"),
    ("ChampEurope Select Fund", "International Equity"),
    ("ChampAsia Pacific Growth", "International Equity"),
    ("ChampEM Leaders ETF", "Emerging Market Equity"),
    ("ChampEM Small Cap", "Emerging Market Equity"),
    ("ChampAggregate Bond Index", "Fixed Income"),
    ("ChampShort Duration Bond", "Fixed Income"),
    ("ChampIntermediate Treasury", "Fixed Income"),
    ("ChampTIPS Inflation Shield", "Fixed Income"),
    ("ChampCorporate Bond Select", "Fixed Income"),
    ("ChampMuni National IG", "Municipal Bonds"),
    ("ChampMuni Short Duration", "Municipal Bonds"),
    ("ChampCA Tax-Exempt", "Municipal Bonds"),
    ("ChampNY Muni Advantage", "Municipal Bonds"),
    ("ChampHigh Yield Core", "High Yield Bonds"),
    ("ChampLoan Participations", "High Yield Bonds"),
    ("ChampREIT Income", "Real Estate"),
    ("ChampPrivate Real Estate", "Real Estate"),
    ("ChampInfrastructure Income", "Infrastructure"),
    ("ChampMLP Energy Fund", "Infrastructure"),
    ("ChampMulti-Asset Income", "Multi-Asset Income"),
    ("ChampBalanced 60/40", "Multi-Asset Income"),
    ("ChampConservative Allocation", "Multi-Asset Income"),
    ("ChampGrowth Allocation", "Multi-Asset Income"),
    ("ChampAlts Diversifier", "Alternatives"),
    ("ChampLong-Short Equity", "Alternatives"),
    ("ChampManaged Futures", "Alternatives"),
    ("ChampAbsolute Return", "Alternatives"),
    ("ChampPrivate Credit", "Alternatives"),
    ("ChampHedge Fund Blend", "Alternatives"),
    ("ChampPrincipal Protection Note 2026", "Structured Notes"),
    ("ChampMarket-Linked CD 2027", "Structured Notes"),
    ("ChampBuffer ETF Q1", "Structured Notes"),
    ("ChampBuffer ETF Q2", "Structured Notes"),
    ("ChampTarget 2030 Fund", "Target Date"),
    ("ChampTarget 2035 Fund", "Target Date"),
    ("ChampTarget 2040 Fund", "Target Date"),
    ("ChampTarget 2045 Fund", "Target Date"),
    ("ChampTarget 2050 Fund", "Target Date"),
    ("ChampESG US Equity", "ESG Equity"),
    ("ChampESG International", "ESG Equity"),
    ("ChampESG Fixed Income", "ESG Equity"),
    ("ChampESG Multi-Asset", "ESG Equity"),
    ("ChampBuyWrite Income", "Covered Call Strategy"),
    ("ChampNasdaq Premium Income", "Covered Call Strategy"),
    ("ChampS&P 500 Premium Income", "Covered Call Strategy"),
    ("ChampDividend Capture", "Covered Call Strategy"),
]

PRODUCT_TYPE_VEHICLE = {
    "US Large Cap Equity": "Mutual Fund",
    "US Small Cap Equity": "Mutual Fund",
    "International Equity": "ETF",
    "Emerging Market Equity": "ETF",
    "Fixed Income": "Mutual Fund",
    "Municipal Bonds": "Mutual Fund",
    "High Yield Bonds": "Mutual Fund",
    "Real Estate": "Interval Fund",
    "Infrastructure": "ETF",
    "Multi-Asset Income": "Mutual Fund",
    "Alternatives": "Interval Fund",
    "Structured Notes": "Structured Product",
    "Target Date": "Mutual Fund",
    "ESG Equity": "ETF",
    "Covered Call Strategy": "ETF",
}

SALES_OUTCOMES = ["Sold", "Interested - Follow-up", "Not Interested", "Under Review", "Already Holds"]
OUTCOME_WEIGHTS = [0.18, 0.25, 0.32, 0.15, 0.10]

CLIENT_RISK_PROFILES = ["Conservative", "Moderate-Conservative", "Moderate", "Moderate-Aggressive", "Aggressive"]


# ─────────────────────────────────────────────
#  Generator class
# ─────────────────────────────────────────────
class SyntheticDataGenerator:
    def __init__(self, config: Dict, seed: int = 42):
        self.config = config
        self.seed = seed
        np.random.seed(seed)
        random.seed(seed)
        Faker.seed(seed)

        self.n_advisors = config.get("advisors_count", 500)
        self.n_products = len(CHAMP_PRODUCT_NAMES)
        self.customers_per_advisor = config.get("customers_per_advisor", 10)
        self.history_months = config.get("sales_history_months", 18)

        self.advisors_df: pd.DataFrame = pd.DataFrame()
        self.products_df: pd.DataFrame = pd.DataFrame()
        self.customers_df: pd.DataFrame = pd.DataFrame()
        self.sales_history_df: pd.DataFrame = pd.DataFrame()
        self.market_data_df: pd.DataFrame = pd.DataFrame()

    # ─── Advisors ───────────────────────────────
    def generate_advisors(self) -> pd.DataFrame:
        records = []
        for i in range(self.n_advisors):
            city, state = random.choice(US_METRO_AREAS)
            aum = self._sample_aum()
            tenure = int(np.random.gamma(shape=3.5, scale=4.0)) + 1
            certs = random.sample(CERTIFICATIONS, k=random.randint(1, 3))
            specs = random.sample(SPECIALIZATIONS, k=random.randint(1, 3))
            engagement = self._calc_engagement_score(aum, tenure)
            records.append({
                "advisor_id": f"ADV-{str(i+1).zfill(5)}",
                "advisor_name": fake.name(),
                "firm": random.choice(ADVISOR_FIRMS),
                "city": city,
                "state": state,
                "email": fake.email(),
                "phone": fake.phone_number(),
                "years_experience": min(tenure, 35),
                "aum_managed": round(aum, -3),
                "num_clients": int(aum / np.random.uniform(200_000, 600_000)),
                "certifications": ", ".join(certs),
                "specializations": ", ".join(specs),
                "primary_specialization": specs[0],
                "engagement_score": round(engagement, 2),
                "login_frequency_weekly": round(np.random.beta(4, 2) * 7, 1),
                "product_views_30d": int(np.random.poisson(12 + engagement * 0.4)),
                "last_login_days_ago": int(np.random.exponential(scale=3)),
                "territory": self._get_territory(state),
                "avg_deal_size": round(np.random.uniform(50_000, min(aum * 0.05, 5_000_000)), -3),
                "conversion_rate_historical": round(np.random.beta(3, 10) * 0.6 + 0.08, 3),
                "preferred_risk_profile": random.choice(CLIENT_RISK_PROFILES),
                "years_with_firm": min(int(np.random.uniform(1, tenure + 1)), tenure),
                "linkedin_connections": int(np.random.lognormal(6.0, 0.6)),
                "created_at": (datetime.now() - timedelta(days=int(np.random.uniform(30, 1095)))).isoformat(),
            })

        self.advisors_df = pd.DataFrame(records)
        return self.advisors_df

    def _sample_aum(self) -> float:
        # Log-normal: median ~$45M, long tail to $2B
        raw = np.random.lognormal(mean=17.5, sigma=1.2)
        return float(np.clip(raw, 2_000_000, 2_500_000_000))

    def _calc_engagement_score(self, aum: float, tenure: int) -> float:
        base = (np.log10(max(aum, 1e6)) - 6) / (9 - 6)
        tenure_bonus = min(tenure / 30, 1.0) * 0.2
        noise = np.random.normal(0, 0.05)
        return float(np.clip(base * 80 + tenure_bonus * 20 + noise * 10, 5, 100))

    def _get_territory(self, state: str) -> str:
        east = {"NY", "PA", "NJ", "CT", "MA", "MD", "VA", "NC", "SC", "FL", "GA"}
        midwest = {"IL", "OH", "MI", "IN", "WI", "MN", "MO", "IA", "KS", "NE"}
        south = {"TX", "TN", "AL", "MS", "LA", "AR", "OK", "KY", "WV"}
        west = {"CA", "WA", "OR", "CO", "AZ", "NV", "UT", "NM", "ID", "MT"}
        if state in east:
            return "East"
        elif state in midwest:
            return "Midwest"
        elif state in south:
            return "South"
        elif state in west:
            return "West"
        return "Central"

    # ─── Products ───────────────────────────────
    def generate_products(self) -> pd.DataFrame:
        records = []
        for i, (name, category) in enumerate(CHAMP_PRODUCT_NAMES):
            vehicle = PRODUCT_TYPE_VEHICLE[category]
            is_equity = "Equity" in category or "ESG" in category
            is_bond = "Bond" in category or "Municipal" in category or "Fixed" in category
            is_alt = category in ["Alternatives", "Real Estate", "Infrastructure", "Structured Notes"]
            is_covered_call = category == "Covered Call Strategy"

            ytd = self._sample_ytd(category)
            expense = self._sample_expense(vehicle, is_alt)
            fund_aum = float(np.random.lognormal(19.5, 1.1))

            records.append({
                "product_id": f"PROD-{str(i+1).zfill(3)}",
                "product_name": name,
                "category": category,
                "vehicle": vehicle,
                "ticker": self._make_ticker(name),
                "fund_aum_usd": round(fund_aum, -5),
                "inception_date": (datetime.now() - timedelta(days=int(np.random.uniform(365, 7300)))).strftime("%Y-%m-%d"),
                "expense_ratio_pct": round(expense, 2),
                "min_investment_usd": self._sample_min_investment(vehicle, is_alt),
                "ytd_return_pct": round(ytd, 2),
                "one_yr_return_pct": round(ytd + np.random.normal(1.5, 3.0), 2),
                "three_yr_return_pct": round(ytd + np.random.normal(4.0, 4.5), 2),
                "five_yr_return_pct": round(ytd + np.random.normal(8.0, 5.0), 2),
                "risk_rating": self._get_risk_rating(category),
                "morningstar_rating": random.choices([1, 2, 3, 4, 5], weights=[5, 10, 30, 35, 20])[0],
                "distribution_yield_pct": round(max(0, np.random.uniform(0.0, 5.5) if not is_alt else np.random.uniform(2.0, 9.0)), 2),
                "sharpe_ratio": round(np.random.uniform(-0.2, 2.8), 2),
                "beta": round(np.random.uniform(0.1, 1.6) if is_equity else np.random.uniform(0.0, 0.5), 2),
                "target_client": self._get_target_client(category),
                "requires_accredited": is_alt and vehicle == "Interval Fund",
                "sales_load_pct": round(random.choices([0, 0, 0, 3.75, 5.25], weights=[40, 20, 10, 15, 15])[0], 2),
                "12b1_fee_pct": round(random.choices([0, 0.25, 0.50, 1.00], weights=[60, 20, 10, 10])[0], 2),
                "launch_year": int((datetime.now() - timedelta(days=int(np.random.uniform(365, 7300)))).year),
            })

        self.products_df = pd.DataFrame(records)
        return self.products_df

    def _sample_ytd(self, category: str) -> float:
        base = {
            "US Large Cap Equity": (16.8, 8.0),
            "US Small Cap Equity": (9.4, 12.0),
            "International Equity": (12.1, 9.5),
            "Emerging Market Equity": (7.3, 14.0),
            "Fixed Income": (4.2, 3.5),
            "Municipal Bonds": (3.8, 2.8),
            "High Yield Bonds": (6.5, 4.5),
            "Real Estate": (8.3, 10.0),
            "Infrastructure": (11.2, 7.5),
            "Multi-Asset Income": (7.8, 5.5),
            "Alternatives": (5.4, 8.5),
            "Structured Notes": (6.1, 4.0),
            "Target Date": (10.2, 7.0),
            "ESG Equity": (14.5, 9.0),
            "Covered Call Strategy": (9.8, 6.5),
        }.get(category, (8.0, 7.0))
        return float(np.random.normal(base[0], base[1]))

    def _sample_expense(self, vehicle: str, is_alt: bool) -> float:
        if is_alt:
            return float(np.random.uniform(0.95, 1.85))
        if vehicle == "ETF":
            return float(np.random.uniform(0.04, 0.45))
        if vehicle == "Mutual Fund":
            return float(np.random.uniform(0.35, 1.25))
        if vehicle == "Structured Product":
            return float(np.random.uniform(0.00, 0.20))
        return float(np.random.uniform(0.50, 1.50))

    def _sample_min_investment(self, vehicle: str, is_alt: bool) -> int:
        if is_alt:
            return int(random.choice([25_000, 50_000, 100_000, 250_000]))
        if vehicle == "ETF":
            return 0
        if vehicle == "Mutual Fund":
            return int(random.choice([1_000, 2_500, 5_000, 10_000]))
        if vehicle == "Structured Product":
            return int(random.choice([10_000, 25_000, 50_000]))
        return 5_000

    def _make_ticker(self, name: str) -> str:
        words = name.replace("ChampInvestors", "").replace("Champ", "").split()
        raw = "".join(w[0] for w in words if w and w[0].isupper())[:5]
        return (raw + "X")[:5].upper()

    def _get_risk_rating(self, category: str) -> int:
        mapping = {
            "Municipal Bonds": 1, "Fixed Income": 2, "Target Date": 2,
            "Multi-Asset Income": 2, "Structured Notes": 2,
            "US Large Cap Equity": 3, "International Equity": 3, "ESG Equity": 3,
            "Covered Call Strategy": 3, "Real Estate": 3,
            "US Small Cap Equity": 4, "High Yield Bonds": 4,
            "Infrastructure": 3, "Emerging Market Equity": 4,
            "Alternatives": 4,
        }
        return mapping.get(category, 3)

    def _get_target_client(self, category: str) -> str:
        if category in ["Alternatives", "Real Estate", "Structured Notes"]:
            return "Accredited Investors / HNWI"
        if category in ["Municipal Bonds"]:
            return "High Income Tax Bracket"
        if category in ["Target Date"]:
            return "Retirement Savers"
        if category in ["Covered Call Strategy", "Multi-Asset Income"]:
            return "Income-Seeking Retirees"
        return "Broad Retail / Wealth Management"

    # ─── Customers ──────────────────────────────
    def generate_customers(self) -> pd.DataFrame:
        if self.advisors_df.empty:
            self.generate_advisors()

        records = []
        for _, adv in self.advisors_df.iterrows():
            n = int(np.random.poisson(self.customers_per_advisor)) + 1
            for _ in range(n):
                net_worth = float(np.random.lognormal(14.5, 1.3))
                net_worth = np.clip(net_worth, 100_000, 100_000_000)
                invested = net_worth * np.random.uniform(0.30, 0.85)
                age = int(np.clip(np.random.normal(58, 12), 28, 90))

                held_product_ids = []
                if not self.products_df.empty:
                    n_products = random.randint(1, 5)
                    held_product_ids = self.products_df.sample(n_products)["product_id"].tolist()

                records.append({
                    "customer_id": f"CUST-{str(len(records)+1).zfill(6)}",
                    "advisor_id": adv["advisor_id"],
                    "customer_name": fake.name(),
                    "age": age,
                    "state": adv["state"],
                    "net_worth_usd": round(net_worth, -3),
                    "investable_assets_usd": round(invested, -3),
                    "annual_income_usd": round(float(np.random.lognormal(11.8, 0.7)), -3),
                    "risk_tolerance": random.choice(CLIENT_RISK_PROFILES),
                    "investment_horizon_years": max(1, min(40, 65 - age + random.randint(-5, 10))),
                    "tax_bracket_pct": random.choice([22, 24, 32, 35, 37]),
                    "currently_held_products": ", ".join(held_product_ids),
                    "relationship_years": round(np.random.exponential(4.5), 1),
                    "last_review_days_ago": int(np.random.exponential(60)),
                    "preferred_contact": random.choice(["Email", "Phone", "In-Person", "Video Call"]),
                    "is_accredited_investor": net_worth > 1_000_000,
                    "retirement_account_pct": round(np.random.uniform(0.0, 1.0), 2),
                })

        self.customers_df = pd.DataFrame(records)
        return self.customers_df

    # ─── Sales History ───────────────────────────
    def generate_sales_history(self) -> pd.DataFrame:
        if self.advisors_df.empty:
            self.generate_advisors()
        if self.products_df.empty:
            self.generate_products()

        records = []
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30 * self.history_months)

        for _, adv in self.advisors_df.iterrows():
            n_pitches = int(np.random.poisson(adv["login_frequency_weekly"] * 4 * self.history_months * 0.6) + 2)
            pitches_products = self.products_df.sample(min(n_pitches, len(self.products_df)), replace=n_pitches > len(self.products_df))

            for _, prod in pitches_products.iterrows():
                pitch_date = start_date + timedelta(
                    seconds=random.randint(0, int((end_date - start_date).total_seconds()))
                )
                outcome = self._determine_outcome(adv, prod)
                sold = outcome == "Sold"
                deal_value = float(np.random.uniform(
                    adv["avg_deal_size"] * 0.3, adv["avg_deal_size"] * 3.0
                )) if sold else 0.0

                records.append({
                    "interaction_id": f"INT-{str(len(records)+1).zfill(7)}",
                    "advisor_id": adv["advisor_id"],
                    "product_id": prod["product_id"],
                    "pitch_date": pitch_date.strftime("%Y-%m-%d"),
                    "outcome": outcome,
                    "sold": int(sold),
                    "deal_value_usd": round(deal_value, -2),
                    "pitch_channel": random.choice(["Email", "Phone", "In-Person", "Video Call", "Salesforce Email"]),
                    "follow_up_count": random.randint(0, 5) if outcome == "Interested - Follow-up" else 0,
                    "time_to_close_days": int(np.random.exponential(12)) if sold else None,
                    "advisor_rating": round(np.random.uniform(3.0, 5.0) if sold else np.random.uniform(1.5, 4.0), 1),
                    "pitch_feedback_score": int(np.random.uniform(3, 5) if sold else np.random.uniform(1, 4)),
                    "sales_rep_id": f"REP-{str(random.randint(1, 50)).zfill(3)}",
                    "quarter": f"Q{(pitch_date.month - 1) // 3 + 1} {pitch_date.year}",
                    "cycle": min(int((pitch_date - start_date).days / 30 / 2) + 1, 7),
                })

        self.sales_history_df = pd.DataFrame(records)
        self.sales_history_df["pitch_date"] = pd.to_datetime(self.sales_history_df["pitch_date"])
        return self.sales_history_df

    def _determine_outcome(self, adv: pd.Series, prod: pd.Series) -> str:
        base_p = adv["conversion_rate_historical"]
        aum_factor = np.log10(adv["aum_managed"]) / 10
        engagement_factor = adv["engagement_score"] / 100 * 0.15
        risk_match = 0.10 if self._risk_match(adv["preferred_risk_profile"], prod["risk_rating"]) else -0.05
        score = base_p + aum_factor * 0.08 + engagement_factor + risk_match
        score = float(np.clip(score, 0.05, 0.60))
        adjusted_weights = [score, 0.25, max(0.05, 0.38 - score), 0.15, 0.10]
        total = sum(adjusted_weights)
        norm_weights = [w / total for w in adjusted_weights]
        return random.choices(SALES_OUTCOMES, weights=norm_weights)[0]

    def _risk_match(self, advisor_risk_pref: str, product_risk: int) -> bool:
        mapping = {"Conservative": [1, 2], "Moderate-Conservative": [1, 2, 3],
                   "Moderate": [2, 3, 4], "Moderate-Aggressive": [3, 4, 5], "Aggressive": [4, 5]}
        return product_risk in mapping.get(advisor_risk_pref, [1, 2, 3, 4, 5])

    # ─── LinkedIn Profiles ───────────────────────
    def generate_linkedin_profiles(self) -> List[Dict]:
        if self.advisors_df.empty:
            self.generate_advisors()

        profiles = []
        for _, adv in self.advisors_df.iterrows():
            past_firms = [random.choice(ADVISOR_FIRMS) for _ in range(random.randint(0, 3))]
            profiles.append({
                "advisor_id": adv["advisor_id"],
                "linkedin_url": f"https://linkedin.com/in/{adv['advisor_name'].lower().replace(' ', '-')}-{adv['advisor_id'][-5:].lower()}",
                "headline": f"{adv['certifications'].split(',')[0].strip()} | {adv['primary_specialization']} | {adv['firm']}",
                "summary": self._build_linkedin_summary(adv),
                "connections": adv["linkedin_connections"],
                "endorsements": {
                    "Financial Planning": random.randint(10, 99),
                    "Wealth Management": random.randint(5, 60),
                    "Retirement Planning": random.randint(5, 50),
                    "Investment Management": random.randint(3, 45),
                },
                "recent_activity": {
                    "posts_last_30d": random.randint(0, 15),
                    "last_post_topic": random.choice([
                        "market volatility", "retirement strategies", "tax planning",
                        "ESG investing", "inflation hedging", "alternative assets"
                    ]),
                    "engagement_rate": round(np.random.beta(2, 8) * 0.15, 3),
                },
                "work_history": [
                    {"firm": f, "role": "Financial Advisor", "years": random.randint(1, 5)}
                    for f in past_firms
                ] + [{"firm": adv["firm"], "role": "Senior Financial Advisor", "years": adv["years_with_firm"]}],
                "education": {
                    "degree": random.choice(["B.S. Finance", "B.A. Economics", "MBA", "B.S. Business Administration"]),
                    "school": fake.company() + " University",
                    "year": int(datetime.now().year - adv["years_experience"] - random.randint(22, 26) + adv["years_experience"]),
                },
            })
        return profiles

    def _build_linkedin_summary(self, adv: pd.Series) -> str:
        return (
            f"Experienced financial advisor with {adv['years_experience']} years helping clients "
            f"achieve their financial goals. Specializing in {adv['primary_specialization'].lower()}, "
            f"I manage over {self._format_aum(adv['aum_managed'])} for {adv['num_clients']} clients across "
            f"{adv['state']}. Holding {adv['certifications']} credentials with deep expertise in "
            f"portfolio construction and risk management."
        )

    def _format_aum(self, aum: float) -> str:
        if aum >= 1e9:
            return f"${aum/1e9:.1f}B"
        return f"${aum/1e6:.0f}M"

    # ─── Market Conditions ───────────────────────
    def generate_market_data(self) -> pd.DataFrame:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30 * self.history_months)
        dates = pd.date_range(start_date, end_date, freq="B")

        np.random.seed(self.seed + 99)
        n = len(dates)
        sp500_returns = np.random.normal(0.0004, 0.011, n)
        bond_returns = np.random.normal(0.0001, 0.003, n)
        # Mean-reverting (Ornstein-Uhlenbeck) process so VIX hovers around a
        # realistic level (~17) with occasional spikes, instead of a driftless
        # random walk that collapses onto the clip floor and flatlines.
        vix = np.empty(n)
        vix[0] = 16.0
        for _t in range(1, n):
            vix[_t] = vix[_t - 1] + 0.15 * (17.0 - vix[_t - 1]) + np.random.normal(0, 0.8)
        vix = np.clip(vix, 11, 65)
        fed_rate = np.ones(n) * 5.25 + np.cumsum(np.random.normal(0, 0.002, n))
        fed_rate = np.clip(fed_rate, 4.25, 5.50)

        records = []
        sp500_level = 4800.0
        bond_level = 100.0
        for i, d in enumerate(dates):
            sp500_level *= (1 + sp500_returns[i])
            bond_level *= (1 + bond_returns[i])
            records.append({
                "date": d.strftime("%Y-%m-%d"),
                "sp500_level": round(sp500_level, 2),
                "sp500_daily_return_pct": round(sp500_returns[i] * 100, 4),
                "agg_bond_level": round(bond_level, 2),
                "vix": round(float(vix[i]), 2),
                "fed_funds_rate_pct": round(float(fed_rate[i]), 2),
                "10yr_treasury_yield_pct": round(float(fed_rate[i] - np.random.uniform(0.3, 1.2)), 2),
                "credit_spread_bps": round(float(np.random.uniform(80, 250)), 0),
                "market_sentiment": "Risk-On" if sp500_returns[i] > 0 and float(vix[i]) < 20 else (
                    "Risk-Off" if float(vix[i]) > 25 else "Neutral"
                ),
            })

        self.market_data_df = pd.DataFrame(records)
        return self.market_data_df

    # ─── Orchestrated save ──────────────────────
    def generate_all(self, output_dir: str) -> Dict[str, str]:
        raw_dir = output_dir  # caller already passes the raw/ path
        os.makedirs(os.path.join(raw_dir, "advisors"), exist_ok=True)
        os.makedirs(os.path.join(raw_dir, "customers"), exist_ok=True)
        os.makedirs(os.path.join(raw_dir, "products"), exist_ok=True)
        os.makedirs(os.path.join(raw_dir, "market"), exist_ok=True)

        self.generate_advisors()
        self.generate_products()
        self.generate_customers()
        self.generate_sales_history()
        linkedin = self.generate_linkedin_profiles()
        self.generate_market_data()

        paths = {}

        p = os.path.join(raw_dir, "advisors", "advisors.csv")
        self.advisors_df.to_csv(p, index=False)
        paths["advisors"] = p

        p = os.path.join(raw_dir, "products", "products.csv")
        self.products_df.to_csv(p, index=False)
        paths["products"] = p

        p = os.path.join(raw_dir, "customers", "customers.csv")
        self.customers_df.to_csv(p, index=False)
        paths["customers"] = p

        p = os.path.join(raw_dir, "advisors", "sales_history.csv")
        self.sales_history_df.to_csv(p, index=False)
        paths["sales_history"] = p

        p = os.path.join(raw_dir, "advisors", "linkedin_profiles.json")
        with open(p, "w") as f:
            json.dump(linkedin, f, indent=2)
        paths["linkedin"] = p

        p = os.path.join(raw_dir, "market", "market_data.csv")
        self.market_data_df.to_csv(p, index=False)
        paths["market_data"] = p

        return paths

    def summary(self) -> Dict:
        return {
            "advisors": len(self.advisors_df),
            "products": len(self.products_df),
            "customers": len(self.customers_df),
            "sales_interactions": len(self.sales_history_df),
            "market_trading_days": len(self.market_data_df),
            "overall_conversion_rate": round(self.sales_history_df["sold"].mean() * 100, 2) if not self.sales_history_df.empty else 0,
            "total_deal_value_usd": int(self.sales_history_df["deal_value_usd"].sum()) if not self.sales_history_df.empty else 0,
        }
