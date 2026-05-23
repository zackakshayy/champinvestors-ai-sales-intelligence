import os
import json
import hashlib
from datetime import datetime
from typing import Any, Dict, List
import pandas as pd
import numpy as np


def ensure_dirs(paths: List[str]) -> None:
    for path in paths:
        os.makedirs(path, exist_ok=True)


def save_json(data: Any, filepath: str, indent: int = 2) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w") as f:
        json.dump(data, f, indent=indent, default=str)


def load_json(filepath: str) -> Any:
    with open(filepath) as f:
        return json.load(f)


def generate_id(prefix: str, seed_val: str) -> str:
    hash_val = hashlib.md5(seed_val.encode()).hexdigest()[:8].upper()
    return f"{prefix}-{hash_val}"


def format_currency(value: float) -> str:
    if value >= 1_000_000_000:
        return f"${value/1_000_000_000:.1f}B"
    elif value >= 1_000_000:
        return f"${value/1_000_000:.1f}M"
    elif value >= 1_000:
        return f"${value/1_000:.0f}K"
    return f"${value:.0f}"


def format_percent(value: float) -> str:
    return f"{value*100:.2f}%"


def log_dataframe_info(df: pd.DataFrame, name: str) -> Dict:
    info = {
        "name": name,
        "rows": len(df),
        "columns": len(df.columns),
        "memory_mb": round(df.memory_usage(deep=True).sum() / 1e6, 2),
        "null_pct": round(df.isnull().mean().mean() * 100, 2),
        "generated_at": datetime.now().isoformat(),
    }
    return info


def winsorize(series: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    lo = series.quantile(lower)
    hi = series.quantile(upper)
    return series.clip(lo, hi)


def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    return a / b if b != 0 else default
