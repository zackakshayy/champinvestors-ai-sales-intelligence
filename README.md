# ⚡ ChampInvestors LLP — AI-Powered Sales Intelligence Loop

> **Maximising US Market Share through Continuous Iteration for Financial Advisor Engagement**

A production-grade, agentic AI system that scores 500+ financial advisors across 52 ChampInvestors products, explains every prediction with SHAP values, generates persona-aware email pitches, and improves continuously through a 5-layer feedback loop.

---

## Architecture — 5-Layer Iterative Pipeline

```
┌──────────────────────────────────────────────────────────────────┐
│  LAYER 1  │  Foundations & Architecture                          │
│           │  ConfigManager · DataGovernancePolicy                │
├──────────────────────────────────────────────────────────────────┤
│  LAYER 2  │  Multi-Source Data Acquisition                       │
│           │  SyntheticDataGenerator · DataNormalizer             │
│           │  DataQualityMonitor (25 checks)                      │
├──────────────────────────────────────────────────────────────────┤
│  LAYER 3  │  Core ML Models & Interpretability                   │
│           │  FeatureEngineer (34 features)                       │
│           │  PropensityModel  XGBoost + Platt Calibration        │
│           │  ProductRecommendationModel (top-5 per advisor)      │
│           │  ModelInterpretability  SHAP TreeExplainer           │
│           │  ModelMetricsReporter                                │
├──────────────────────────────────────────────────────────────────┤
│  LAYER 4  │  AI Agent & Salesforce Integration                   │
│           │  PitchGenerator  (mock LLM → real Claude API)        │
│           │  PromptTemplates  3 persona-aware templates          │
│           │  SalesforceClient (mock → real simple_salesforce)    │
│           │  FeedbackHandler  thumbs + Likert capture            │
├──────────────────────────────────────────────────────────────────┤
│  LAYER 5  │  Pilot, Feedback & Continuous Improvement            │
│           │  PilotRunner  10-rep × 30-day simulation             │
│           │  FeedbackLoopAnalyzer  retraining signals            │
│           │  ModelRetrainer  drift detection · augmentation      │
└──────────────────────────────────────────────────────────────────┘
```

---

## Key Results (POC Run)

| Metric | Value |
|--------|-------|
| Advisors scored | 500 |
| Products | 52 |
| Advisor × product pairs | 26,000 |
| Sales interactions (synthetic) | 25,970 |
| **Model ROC-AUC** | **0.9884** |
| **Lift @ Top 10%** | **3.92×** |
| CV ROC-AUC (5-fold) | 0.9874 ± 0.0017 |
| Pitches generated | 500 |
| Rep thumbs-up rate | 88.2% |
| Pilot conversion rate | 83.2% |

---

## Project Structure

```
SalesAgent_MASAI/
├── main.py                          # Full 5-layer pipeline orchestrator
├── config.yaml                      # All tunable settings
├── requirements.txt
├── .env.example                     # Template — copy to .env and fill in keys
│
├── src/
│   ├── layer1_foundations/
│   │   ├── config_manager.py        # YAML config + .env injection
│   │   └── governance.py            # PII masking, retention, purpose validation
│   │
│   ├── layer2_data/
│   │   ├── synthetic_data_generator.py   # Generates all realistic synthetic data
│   │   ├── data_normalizer.py            # Unified schema + cross-feature joins
│   │   └── quality_monitor.py            # 25 schema/range/referential checks
│   │
│   ├── layer3_models/
│   │   ├── feature_engineer.py      # 34-feature matrix with interaction terms
│   │   ├── propensity_model.py      # XGBoost + Platt calibration
│   │   ├── recommendation_model.py  # Top-K with diversification constraint
│   │   ├── interpretability.py      # SHAP TreeExplainer + NL explanations
│   │   └── model_metrics.py         # ROC-AUC, AP, lift curves, score dist.
│   │
│   ├── layer4_agent/
│   │   ├── pitch_generator.py       # LLM engine (mock or real Claude API)
│   │   ├── prompt_templates.py      # standard / follow_up / high_conviction
│   │   ├── salesforce_client.py     # Mock Salesforce Lead/Opportunity sync
│   │   └── feedback_handler.py      # Thumbs + Likert score collection
│   │
│   ├── layer5_improvement/
│   │   ├── pilot_runner.py          # 10-rep × 30-day simulation
│   │   ├── feedback_loop.py         # Retraining signals + SHAP quality
│   │   └── retrainer.py             # KS drift · data augmentation · delta
│   │
│   └── utils/
│       ├── logger.py                # Rich/loguru coloured logging
│       └── helpers.py               # Currency formatting, safe JSON, etc.
│
├── ui/
│   ├── app.py                       # FastAPI server (11 REST endpoints + SSE)
│   └── static/
│       └── index.html               # Dark-theme SPA (Chart.js, no framework)
│
└── data/                            # ⚠️  gitignored — generated at runtime
    ├── input/raw/                   # Synthetic CSV/JSON datasets
    ├── input/processed/             # Normalised cross-feature tables
    └── output/
        ├── models/                  # Serialised XGBoost + metadata
        ├── pitches/                 # Generated email pitches (CSV + JSON)
        ├── feedback/                # Sales rep feedback
        └── reports/                 # SHAP importance, metrics, cycle reports
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/champinvestors-ai-sales-intelligence.git
cd champinvestors-ai-sales-intelligence
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — ANTHROPIC_API_KEY is only needed if use_mock: false in config.yaml
```

### 3. Run the full pipeline (generates all data + trains models)

```bash
python main.py
```

Expected runtime: **~7 seconds** end-to-end. Outputs written to `data/`.

### 4. Launch the dashboard UI

```bash
python -m uvicorn ui.app:app --host 0.0.0.0 --port 8000 --reload
# Open http://localhost:8000
```

---

## Configuration (`config.yaml`)

| Key | Default | Description |
|-----|---------|-------------|
| `data.advisors_count` | 500 | Number of synthetic advisors |
| `data.seed` | 42 | Global random seed |
| `model.propensity.n_estimators` | 300 | XGBoost trees |
| `model.recommendation.top_k` | 5 | Products per advisor |
| `llm.use_mock` | `true` | `false` = real Claude API calls |
| `llm.model` | `claude-sonnet-4-6` | Anthropic model ID |
| `pilot.sales_reps_count` | 10 | Simulated reps |
| `pilot.simulation_days` | 30 | Pilot duration |

---

## Enabling Real LLM Pitches

```yaml
# config.yaml
llm:
  use_mock: false
  model: "claude-sonnet-4-6"
```

```bash
# .env
ANTHROPIC_API_KEY=sk-ant-...
```

The `PitchGenerator` will call the Anthropic Claude API with SHAP-grounded prompts, generating fully personalised, compliance-aware pitch emails.

---

## Enabling Real Salesforce Integration

```bash
# .env
SALESFORCE_CLIENT_ID=...
SALESFORCE_CLIENT_SECRET=...
SALESFORCE_USERNAME=admin@champinvestors.com
SALESFORCE_PASSWORD=...
```

```python
# src/layer4_agent/salesforce_client.py
# Replace _api_call() stub with simple_salesforce:
from simple_salesforce import Salesforce
sf = Salesforce(username=..., password=..., security_token=...)
```

---

## Data Privacy & Governance

All data is **100% synthetic** — generated by Faker + NumPy. No real advisor, customer, or financial data is used anywhere.

The `DataGovernancePolicy` class enforces:
- **PII pseudonymisation** via SHA-256 hashing
- **Purpose limitation** — 5 approved use cases
- **Retention policies** — per dataset type
- **Audit logging** — every data access is logged

The `data/` directory is fully **gitignored** to prevent any synthetic PII (names, emails, pitch bodies) from reaching source control.

---

## Dashboard Sections

| Section | Description |
|---------|-------------|
| **Dashboard** | 6 KPI cards + SHAP importance + Propensity tier distribution + Market charts |
| **L2 — Data** | Searchable advisor table (500 rows) + Product cards (52 products) |
| **L3 — Models** | ROC-AUC/F1/Precision/Recall + full SHAP + lift curve + feedback distribution |
| **L4 — Pitches** | 500 pitch cards filterable by propensity tier + full pitch modal |
| **L5 — Pilot** | Daily conversion chart + rep leaderboard + product conversion rates |
| **Pipeline Runner** | One-click re-run with live streaming terminal output |

---

## Iterative Sprint Cycles

| Cycle | Layers Active | Focus |
|-------|--------------|-------|
| 1–3 | L1, L2 | Architecture, data acquisition, schema design |
| 2–5 | L2, L3 | ML model training, SHAP interpretability |
| 4–6 | L3, L4 | Pitch generation, Salesforce integration |
| 4–7 | L4, L5 | Feedback loop, model retraining, prompt refinement |
| 6–7 | L5 | Full US market scale, impact analysis |

---

## License

MIT — see `LICENSE`.

---

*© 2026 ChampInvestors LLP — AI Sales Intelligence POC*
