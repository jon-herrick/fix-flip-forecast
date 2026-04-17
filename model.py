"""
Fix & Flip Profit Forecasting — Model
======================================
Takes the macro_features.csv from pipeline.py and your deal_log.csv
and trains a model to predict profit margin given market conditions.

Usage:
    1. Fill out deal_log_template.csv with your real deals
    2. Run pipeline.py first to generate macro_features.csv
    3. Run this script: python model.py

The model predicts: profit_margin_pct given current macro conditions
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, r2_score
import warnings
warnings.filterwarnings("ignore")

DATA_DIR = "data"


def load_and_join(deal_log_path: str, features_path: str) -> pd.DataFrame:
    """
    Join deal log to macro features by purchase_date.
    Each deal gets the macro snapshot from the month it was purchased.
    """
    deals    = pd.read_csv(deal_log_path, parse_dates=["purchase_date"])
    features = pd.read_csv(features_path, index_col=0, parse_dates=True)

    # Snap purchase_date to month-start for joining
    deals["month_key"] = deals["purchase_date"].dt.to_period("M").dt.to_timestamp("MS")
    features.index     = features.index.to_period("M").to_timestamp("MS")

    merged = deals.merge(features, left_on="month_key", right_index=True, how="left")
    return merged


def get_macro_features(df: pd.DataFrame) -> list:
    """Return only the macro/market feature columns (not deal-specific)."""
    deal_cols = [
        "deal_id", "address", "city", "zip_code", "county", "state",
        "purchase_date", "sale_date", "purchase_price", "rehab_cost",
        "holding_months", "sale_price", "closing_costs_buy", "closing_costs_sell",
        "carrying_costs", "agent_commission", "profit", "profit_margin_pct",
        "arv", "arv_accuracy_pct", "bedrooms", "bathrooms", "sqft", "lot_sqft",
        "year_built", "property_type", "condition_at_buy", "school_district",
        "days_on_market", "cash_or_financed", "notes", "month_key"
    ]
    return [c for c in df.columns if c not in deal_cols]


def train_model(df: pd.DataFrame):
    """
    Train a gradient boosting model to predict profit_margin_pct.
    Uses TimeSeriesSplit so we never train on future data.
    """
    TARGET = "profit_margin_pct"
    macro_cols = get_macro_features(df)

    # OC-specific deal-level property features
    property_cols = [
        "purchase_price", "rehab_cost", "bedrooms", "bathrooms",
        "sqft", "lot_sqft", "year_built", "holding_months",
        "days_on_market", "arv",
    ]
    feature_cols = [c for c in macro_cols + property_cols if c in df.columns]

    X = df[feature_cols].fillna(df[feature_cols].median())
    y = df[TARGET]

    # Remove rows with missing target
    mask = y.notna()
    X, y = X[mask], y[mask]

    if len(X) < 5:
        print("⚠️  Not enough deals to train yet. Keep logging deals!")
        print("   Model will be ready once you have ~20+ completed deals.")
        return None, feature_cols

    # Time-series aware CV
    tscv = TimeSeriesSplit(n_splits=min(5, len(X)//2))

    models = {
        "GradientBoosting": GradientBoostingRegressor(n_estimators=100, max_depth=3, random_state=42),
        "RandomForest":     RandomForestRegressor(n_estimators=100, random_state=42),
        "Ridge":            Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=1.0))]),
    }

    print("\n📊 Model Comparison (TimeSeriesSplit CV):")
    print("-" * 45)
    best_model, best_score = None, -np.inf
    for name, model in models.items():
        scores = cross_val_score(model, X, y, cv=tscv, scoring="r2")
        mae    = cross_val_score(model, X, y, cv=tscv, scoring="neg_mean_absolute_error")
        print(f"  {name:<22} R²: {scores.mean():.3f} ± {scores.std():.3f}  |  MAE: {(-mae.mean()):.4f}")
        if scores.mean() > best_score:
            best_score = scores.mean()
            best_model = (name, model)

    # Train final model on all data
    name, model = best_model
    model.fit(X, y)
    print(f"\n🏆 Best model: {name} (R² = {best_score:.3f})")

    # Feature importance (for tree models)
    if hasattr(model, "feature_importances_"):
        importance = pd.Series(model.feature_importances_, index=feature_cols)
        top = importance.nlargest(10)
        print("\n🔍 Top 10 most important features:")
        for feat, imp in top.items():
            bar = "█" * int(imp * 100)
            print(f"  {feat:<35} {bar} {imp:.3f}")

    return model, feature_cols


def predict_current_market(model, feature_cols: list, features_path: str,
                            purchase_price: float, rehab_cost: float,
                            arv: float = None,
                            bedrooms: int = 3, bathrooms: int = 2,
                            sqft: int = 1600, lot_sqft: int = 6000,
                            year_built: int = 1972,
                            holding_months: int = 4,
                            days_on_market: int = 25):
    """
    Given a potential OC deal, predict profit margin using TODAY's macro conditions.
    Default values calibrated for Orange County, CA market.
    """
    features = pd.read_csv(features_path, index_col=0, parse_dates=True)
    latest   = features.iloc[-1]

    total_cost = purchase_price + rehab_cost
    if arv is None:
        arv = total_cost * 1.12   # conservative OC default

    # Build input row
    row = {col: latest.get(col, np.nan) for col in feature_cols}
    row["purchase_price"]  = purchase_price
    row["rehab_cost"]      = rehab_cost
    row["arv"]             = arv
    row["bedrooms"]        = bedrooms
    row["bathrooms"]       = bathrooms
    row["sqft"]            = sqft
    row["lot_sqft"]        = lot_sqft
    row["year_built"]      = year_built
    row["holding_months"]  = holding_months
    row["days_on_market"]  = days_on_market

    X_pred = pd.DataFrame([row])[feature_cols].fillna(0)

    pred_margin      = model.predict(X_pred)[0]
    pred_profit      = total_cost * pred_margin
    pred_sale        = total_cost + pred_profit
    # OC closing costs estimate: ~2% buyer side + 5-6% seller side
    est_closing      = purchase_price * 0.01 + pred_sale * 0.055
    est_net_profit   = pred_profit - est_closing

    print("\n" + "=" * 55)
    print("  📈 Orange County Deal Forecast")
    print("=" * 55)
    print(f"  Purchase price:      ${purchase_price:>12,.0f}")
    print(f"  Rehab cost:          ${rehab_cost:>12,.0f}")
    print(f"  Total invested:      ${total_cost:>12,.0f}")
    print(f"  Your ARV estimate:   ${arv:>12,.0f}")
    print(f"  ─────────────────────────────────────────")
    print(f"  Predicted margin:    {pred_margin*100:>11.1f}%")
    print(f"  Predicted sale:      ${pred_sale:>12,.0f}")
    print(f"  Gross profit:        ${pred_profit:>12,.0f}")
    print(f"  Est. closing costs:  ${est_closing:>12,.0f}")
    print(f"  Est. net profit:     ${est_net_profit:>12,.0f}")
    print("=" * 55)
    print(f"\n  📅 Based on {features.index[-1].strftime('%B %Y')} market conditions")
    print(f"  📍 Market: Orange County, CA")

    return {
        "margin": pred_margin,
        "gross_profit": pred_profit,
        "net_profit": est_net_profit,
        "predicted_sale_price": pred_sale,
    }


# ── Demo with synthetic deal history ──────────────────────────────────────────

def generate_synthetic_deals(features: pd.DataFrame, n_deals: int = 50) -> pd.DataFrame:
    """
    Generate realistic synthetic deal history for Orange County, CA.
    OC median ~$700k-$1.1M range depending on year.
    Replace with your real deal_log.csv once you have data.
    """
    np.random.seed(0)
    sample_dates = features.index[24:].tolist()
    chosen_dates = np.random.choice(sample_dates, n_deals, replace=True)

    oc_cities = ["Anaheim", "Santa Ana", "Irvine", "Huntington Beach",
                 "Garden Grove", "Orange", "Fullerton", "Costa Mesa"]
    oc_zips   = ["92801", "92705", "92612", "92648", "92840",
                 "92867", "92833", "92626"]

    deals = []
    for date in sorted(chosen_dates):
        row = features.loc[date]

        # OC price ranges — scaled to era (prices were lower pre-2020)
        year = date.year
        base_price = 550000 + (year - 2010) * 22000   # rough OC appreciation
        purchase = int(np.random.uniform(base_price * 0.75, base_price * 1.25))
        rehab    = int(np.random.uniform(35000, 110000))
        arv      = int(purchase * np.random.uniform(1.10, 1.22))

        # Margin influenced by real macro features
        base_margin = 0.08   # OC margins tighter than national due to high prices
        if "mortgage_rate_30yr" in row and not np.isnan(row["mortgage_rate_30yr"]):
            base_margin -= (row["mortgage_rate_30yr"] - 4.5) * 0.012
        if "ca_unemployment" in row and not np.isnan(row["ca_unemployment"]):
            base_margin -= (row["ca_unemployment"] - 5.5) * 0.004
        if "consumer_sentiment" in row and not np.isnan(row["consumer_sentiment"]):
            base_margin += (row["consumer_sentiment"] - 80) * 0.0008
        if "zhvi_oc_yoy_pct" in row and not np.isnan(row.get("zhvi_oc_yoy_pct", np.nan)):
            base_margin += row["zhvi_oc_yoy_pct"] * 0.3   # rising OC prices = better margins

        margin = base_margin + np.random.normal(0, 0.025)
        profit = (purchase + rehab) * margin
        idx    = np.random.randint(len(oc_cities))

        deals.append({
            "deal_id":            f"DEAL_{len(deals)+1:03d}",
            "purchase_date":      date,
            "month_key":          date,
            "city":               oc_cities[idx],
            "zip_code":           oc_zips[idx],
            "county":             "Orange",
            "state":              "CA",
            "purchase_price":     purchase,
            "rehab_cost":         rehab,
            "arv":                arv,
            "holding_months":     np.random.randint(3, 8),
            "days_on_market":     int(np.random.uniform(10, 45)),
            "sale_price":         purchase + rehab + profit,
            "profit":             profit,
            "profit_margin_pct":  margin,
            "bedrooms":           np.random.choice([3, 3, 4, 4, 5]),
            "bathrooms":          np.random.choice([2, 2, 3, 3]),
            "sqft":               np.random.randint(1200, 2800),
            "lot_sqft":           np.random.randint(4000, 9000),
            "year_built":         np.random.randint(1950, 2000),
        })
    return pd.DataFrame(deals)


if __name__ == "__main__":
    import os

    features_path = f"{DATA_DIR}/macro_features.csv"

    if not os.path.exists(features_path):
        print("❌ macro_features.csv not found. Run pipeline.py first.")
        exit(1)

    features = pd.read_csv(features_path, index_col=0, parse_dates=True)

    print("🏠 Generating synthetic deal history for demo...")
    deals = generate_synthetic_deals(features)

    model, feature_cols = train_model(deals)

    if model:
        # Example: predict profit on a potential OC deal
        # Anaheim fixer-upper — realistic OC numbers
        predict_current_market(
            model, feature_cols, features_path,
            purchase_price=785000,
            rehab_cost=72000,
            arv=945000,
            bedrooms=3,
            bathrooms=2,
            sqft=1550,
            lot_sqft=6200,
            year_built=1968,
            holding_months=4,
            days_on_market=22,
        )
