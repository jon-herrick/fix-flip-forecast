"""
export_json.py — Dashboard JSON Exporter
=========================================
Reads macro_features.csv → writes dashboard/public/data/dashboard.json
Run this after pipeline.py as part of the daily Mac Mini cron job:

    python pipeline.py && python export_json.py

Then commit and push so Vercel picks up the new data:

    git add dashboard/public/data/dashboard.json
    git commit -m "chore: refresh dashboard data $(date +%Y-%m-%d)"
    git push
"""

import json
import os
import math
from datetime import datetime

import pandas as pd
import numpy as np

FEATURES_PATH = "macro_features.csv"
OUT_PATH      = "dashboard/public/data/dashboard.json"

HISTORY_COLS = [
    "mortgage_rate_30yr",
    "mortgage_rate_30yr_ma3",
    "mortgage_rate_30yr_ma12",
    "months_supply_homes",
    "consumer_sentiment",
    "unemployment_rate",
    "fed_funds_rate",
    "real_mortgage_rate",
    "lumber_ppi",
    "ppi_construction",
    "home_price_index_sp",
    "delinquency_rate",
    "credit_tightening",
    "housing_starts",
    "building_permits",
    "mortgage_rate_volatility",
    # OC / CA columns — present once real FRED key is set
    "ca_unemployment",
    "la_oc_unemployment",
    "ca_home_price_index",
    "la_oc_hpi",
    # Zillow — present once network fetch succeeds
    "zhvi_national",
    "zhvi_oc_metro",
    "zhvi_oc_zip_avg",
    "zhvi_oc_mom_pct",
    "zhvi_oc_yoy_pct",
    "zhvi_national_yoy_pct",
    "oc_price_momentum_vs_national",
    "oc_monthly_payment_est",
    # Yahoo Finance
    "sp500",
    "oil_wti",
    "10yr_treasury",
    "homebuilders",
]

SNAPSHOT_EXTRAS = [
    "consumer_sentiment_lag12",
]


def clean(v):
    """Convert numpy types and NaN → Python-native (null for NaN)."""
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if math.isnan(float(v)) else float(v)
    return v


def build_dashboard_json(df: pd.DataFrame) -> dict:
    # Add mortgage rate volatility (3-month rolling std) if not already present
    if "mortgage_rate_volatility" not in df.columns and "mortgage_rate_30yr" in df.columns:
        df["mortgage_rate_volatility"] = df["mortgage_rate_30yr"].rolling(3).std()

    # Build history — only columns that actually exist in the frame
    hist_cols = [c for c in HISTORY_COLS if c in df.columns]
    hist_df   = df[hist_cols].copy()
    hist_df.index = hist_df.index.strftime("%Y-%m-%d")

    history = []
    for date, row in hist_df.iterrows():
        point = {"date": date}
        for col in hist_cols:
            point[col] = clean(row[col])
        history.append(point)

    # Build snapshot from most recent row
    snap_row   = df.iloc[-1]
    snap_cols  = hist_cols + [c for c in SNAPSHOT_EXTRAS if c in df.columns]
    snapshot   = {"date": df.index[-1].strftime("%Y-%m-%d")}
    for col in snap_cols:
        snapshot[col] = clean(snap_row.get(col, float("nan")))

    return {
        "generated_at": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "data_through": df.index[-1].strftime("%Y-%m-%d"),
        "snapshot": snapshot,
        "history": history,
    }


def main():
    if not os.path.exists(FEATURES_PATH):
        print(f"❌  {FEATURES_PATH} not found. Run pipeline.py first.")
        return

    print(f"📂 Loading {FEATURES_PATH}...")
    df = pd.read_csv(FEATURES_PATH, index_col=0, parse_dates=True)
    df = df.sort_index()
    print(f"   {len(df)} rows, {len(df.columns)} columns, {df.index.min().date()} → {df.index.max().date()}")

    payload = build_dashboard_json(df)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(payload, f, separators=(",", ":"))

    size_kb = os.path.getsize(OUT_PATH) / 1024
    print(f"✅  Wrote {OUT_PATH}  ({size_kb:.1f} KB, {len(payload['history'])} months)")
    print(f"   Snapshot date: {payload['data_through']}")
    print(f"   Columns exported: {len(payload['history'][0]) - 1}")


if __name__ == "__main__":
    main()
