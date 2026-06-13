"""
ChampInvestors UI — FastAPI Server
Serves the SPA and all JSON API endpoints powering the dashboard.
"""

import os
import sys
import json
import asyncio
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

# ── paths ──────────────────────────────────────────────────────────
UI_DIR   = Path(__file__).parent
BASE_DIR = UI_DIR.parent
DATA_DIR = BASE_DIR / "data"
MAIN_PY  = BASE_DIR / "main.py"

sys.path.insert(0, str(BASE_DIR))

app = FastAPI(title="ChampInvestors AI Sales Intelligence", version="1.0.0-POC")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=str(UI_DIR / "static")), name="static")


# ── helpers ────────────────────────────────────────────────────────
def _csv(path: Path) -> Optional[pd.DataFrame]:
    if path and path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None

def _latest(directory: Path, glob: str) -> Optional[Path]:
    if not directory.exists():
        return None
    files = sorted(directory.glob(glob), key=lambda f: f.stat().st_mtime, reverse=True)
    return files[0] if files else None

def _safe_json(obj):
    """Recursively make an object JSON-serialisable."""
    if isinstance(obj, (np.integer, np.int64)):
        return int(obj)
    if isinstance(obj, (np.floating, np.float64)):
        return None if np.isnan(obj) else float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _safe_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_safe_json(v) for v in obj]
    if isinstance(obj, pd.Timestamp):
        return str(obj)
    return obj

def _df_to_records(df: pd.DataFrame, limit: int = None) -> List[Dict]:
    if df is None or df.empty:
        return []
    df = df.copy()
    df = df.replace({np.nan: None, np.inf: None, -np.inf: None})
    rows = df.head(limit) if limit else df
    return [_safe_json(r) for r in rows.to_dict("records")]


# ── routes ─────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    return (UI_DIR / "static" / "index.html").read_text()

@app.get("/api/status")
async def status():
    pitches_dir = DATA_DIR / "output" / "pitches"
    has_data = bool(_latest(pitches_dir, "*.csv"))
    return {"pipeline_run": has_data, "data_dir": str(DATA_DIR)}

@app.get("/api/summary")
async def summary():
    advisors_df  = _csv(DATA_DIR / "input" / "raw" / "advisors" / "advisors.csv")
    products_df  = _csv(DATA_DIR / "input" / "raw" / "products" / "products.csv")
    history_df   = _csv(DATA_DIR / "input" / "raw" / "advisors" / "sales_history.csv")
    pitches_file = _latest(DATA_DIR / "output" / "pitches", "*.csv")
    pitches_df   = _csv(pitches_file)
    fb_file      = _latest(DATA_DIR / "output" / "feedback", "*.csv")
    fb_df        = _csv(fb_file)
    pilot_df     = _csv(DATA_DIR / "output" / "reports" / "pilot_activity.csv")
    metrics_file = _latest(DATA_DIR / "output" / "reports", "model_metrics_*.json")
    metrics      = json.loads(metrics_file.read_text()) if metrics_file else {}
    shap_df      = _csv(DATA_DIR / "output" / "reports" / "shap_importance.csv")

    top_shap_feature = ""
    if shap_df is not None and "display_name" in shap_df.columns:
        top_shap_feature = shap_df.iloc[0]["display_name"]

    return {
        "advisors_count"     : int(len(advisors_df)) if advisors_df is not None else 0,
        "products_count"     : int(len(products_df)) if products_df is not None else 0,
        "interactions_count" : int(len(history_df))  if history_df  is not None else 0,
        "pitches_generated"  : int(len(pitches_df))  if pitches_df  is not None else 0,
        "model_roc_auc"      : float(metrics.get("roc_auc", 0)),
        "model_f1"           : float(metrics.get("f1_score", 0)),
        "lift_top_10pct"     : float(metrics.get("lift_top_10pct", 0)),
        "avg_propensity"     : round(float(pitches_df["propensity_score"].mean()), 3) if pitches_df is not None and "propensity_score" in pitches_df.columns else 0,
        "thumbs_up_rate"     : round(float(fb_df["thumbs"].mean()), 3)               if fb_df     is not None and "thumbs"           in fb_df.columns       else 0,
        "pilot_conversion"   : round(float(pilot_df[pilot_df.get("pitch_sent", pd.Series([0]*len(pilot_df))) == 1]["converted"].mean()), 3) if pilot_df is not None and "converted" in pilot_df.columns else 0,
        "top_shap_feature"   : top_shap_feature,
        "feedback_count"     : int(len(fb_df)) if fb_df is not None else 0,
    }

@app.get("/api/advisors")
async def advisors(page: int = 1, page_size: int = 50, q: str = ""):
    df = _csv(DATA_DIR / "input" / "raw" / "advisors" / "advisors.csv")
    if df is None:
        return {"data": [], "total": 0}
    if q:
        mask = df.astype(str).apply(lambda col: col.str.contains(q, case=False, na=False)).any(axis=1)
        df = df[mask]
    total = len(df)
    df = df.iloc[(page-1)*page_size : page*page_size]
    cols = ["advisor_id","advisor_name","firm","city","state","aum_managed",
            "years_experience","primary_specialization","engagement_score","conversion_rate_historical"]
    cols = [c for c in cols if c in df.columns]
    return {"data": _df_to_records(df[cols]), "total": total}

@app.get("/api/products")
async def products():
    df = _csv(DATA_DIR / "input" / "raw" / "products" / "products.csv")
    if df is None:
        return {"data": []}
    cols = ["product_id","product_name","category","vehicle","ytd_return_pct",
            "one_yr_return_pct","expense_ratio_pct","risk_rating","morningstar_rating",
            "distribution_yield_pct","sharpe_ratio","fund_aum_usd","min_investment_usd","target_client"]
    cols = [c for c in cols if c in df.columns]
    return {"data": _df_to_records(df[cols])}

@app.get("/api/pitches")
async def pitches(tier: str = "", page: int = 1, page_size: int = 20):
    f = _latest(DATA_DIR / "output" / "pitches", "*.csv")
    df = _csv(f)
    if df is None:
        return {"data": [], "total": 0}
    if tier and "propensity_score" in df.columns:
        if tier == "Very High":
            df = df[df["propensity_score"] >= 0.75]
        elif tier == "High":
            df = df[(df["propensity_score"] >= 0.55) & (df["propensity_score"] < 0.75)]
        elif tier == "Medium":
            df = df[(df["propensity_score"] >= 0.35) & (df["propensity_score"] < 0.55)]
    df = df.sort_values("propensity_score", ascending=False) if "propensity_score" in df.columns else df
    total = len(df)
    df = df.iloc[(page-1)*page_size : page*page_size]
    return {"data": _df_to_records(df), "total": total}

@app.get("/api/metrics")
async def metrics():
    f = _latest(DATA_DIR / "output" / "reports", "model_metrics_*.json")
    if not f:
        return {}
    data = json.loads(f.read_text())
    return _safe_json(data)

@app.get("/api/shap")
async def shap():
    df = _csv(DATA_DIR / "output" / "reports" / "shap_importance.csv")
    if df is None:
        return {"labels": [], "values": []}
    top = df.head(15)
    return {
        "labels": top["display_name"].tolist() if "display_name" in top.columns else top["feature"].tolist(),
        "values": [round(float(v), 4) for v in top["mean_abs_shap"].tolist()],
    }

@app.get("/api/pilot")
async def pilot():
    df = _csv(DATA_DIR / "output" / "reports" / "pilot_activity.csv")
    if df is None:
        return {"rep_stats": [], "daily": [], "product_rates": []}

    rep_stats = (
        df.groupby(["rep_id", "rep_name", "territory"])
        .agg(
            sent=("pitch_sent","sum"),
            conversions=("converted","sum"),
            ai_adoption_score=("ai_adoption_score","mean"),
        )
        .reset_index()
    )
    rep_stats["conversion_rate"] = (
        rep_stats["conversions"] / rep_stats["sent"].clip(lower=1)
    ).round(3)
    rep_stats["ai_adoption_score"] = rep_stats["ai_adoption_score"].round(3)

    daily = (
        df.groupby("date")
        .agg(sent=("pitch_sent","sum"), converted=("converted","sum"))
        .reset_index()
        .sort_values("date")
    )

    product_rates = (
        df[df["pitch_sent"] == 1]
        .groupby("product_name")["converted"]
        .mean()
        .nlargest(8)
        .round(3)
        .reset_index()
        .rename(columns={"converted":"rate"})
    )

    return {
        "rep_stats"   : _df_to_records(rep_stats),
        "daily"       : _df_to_records(daily),
        "product_rates": _df_to_records(product_rates),
    }

@app.get("/api/feedback")
async def feedback():
    f = _latest(DATA_DIR / "output" / "feedback", "*.csv")
    df = _csv(f)
    if df is None:
        return {"distribution": {}, "avg_score": 0, "thumbs_up_rate": 0}
    dist = df["score"].value_counts().sort_index().to_dict() if "score" in df.columns else {}
    return {
        "distribution"  : {str(k): int(v) for k, v in dist.items()},
        "avg_score"     : round(float(df["score"].mean()), 2) if "score" in df.columns else 0,
        "thumbs_up_rate": round(float(df["thumbs"].mean()), 3) if "thumbs" in df.columns else 0,
        "total"         : len(df),
    }

@app.get("/api/agent")
async def agent(limit: int = 12):
    f = DATA_DIR / "output" / "reports" / "agent_decisions.json"
    if not f.exists():
        return {"summary": {}, "decisions": []}
    data = json.loads(f.read_text())
    decisions = data.get("decisions", [])
    # return a focused set of full traces for the UI
    return {
        "summary": _safe_json(data.get("summary", {})),
        "decisions": _safe_json(decisions[:limit]),
        "followups": _safe_json(data.get("followups", [])[:20]),
        "escalations": _safe_json(data.get("escalations", [])[:20]),
        "total_decisions": len(decisions),
    }

@app.get("/api/market")
async def market():
    df = _csv(DATA_DIR / "input" / "raw" / "market" / "market_data.csv")
    if df is None:
        return {"dates": [], "sp500": [], "vix": []}
    df = df.sort_values("date").tail(90)
    return {
        "dates" : df["date"].tolist(),
        "sp500" : [round(float(v), 2) for v in df["sp500_level"].tolist()],
        "vix"   : [round(float(v), 2) for v in df["vix"].tolist()],
    }

@app.get("/api/cycle-report")
async def cycle_report():
    f = DATA_DIR / "output" / "reports" / "cycle_1_report.json"
    if not f.exists():
        return {}
    return _safe_json(json.loads(f.read_text()))

@app.post("/api/run-pipeline")
async def run_pipeline():
    """Stream pipeline output line by line via Server-Sent Events."""
    async def event_stream():
        proc = await asyncio.create_subprocess_exec(
            sys.executable, str(MAIN_PY),
            cwd=str(BASE_DIR),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        async for raw_line in proc.stdout:
            line = raw_line.decode("utf-8", errors="replace").rstrip()
            # strip ANSI colour codes for clean terminal display
            import re
            clean = re.sub(r'\x1b\[[0-9;]*m', '', line)
            if clean:
                yield f"data: {clean}\n\n"
        await proc.wait()
        yield "data: __DONE__\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
