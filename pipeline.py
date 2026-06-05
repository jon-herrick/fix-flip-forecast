"""
Fix & Flip Profit Forecasting - Data Pipeline
==============================================
Pulls macro + market data from public sources:
  - FRED (Federal Reserve): mortgage rates, CPI, housing starts, etc.
  - Yahoo Finance: S&P 500, oil prices, market indices
  - Census Bureau: retail sales, building permits
  - Zillow Research: home value index

Outputs a clean, merged dataset ready for modeling.
"""

import os
import time
import requests
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
from fredapi import Fred

# ── Config ─────────────────────────────────────────────────────────────────────
START_DATE = "2010-01-01"
END_DATE   = datetime.today().strftime("%Y-%m-%d")
OUTPUT_DIR = "data"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# NOTE: Get a free FRED API key at https://fred.stlouisfed.org/docs/api/api_key.html
FRED_API_KEY = os.getenv("FRED_API_KEY", "YOUR_FRED_API_KEY_HERE")


# ── FRED Series to Pull ────────────────────────────────────────────────────────
FRED_SERIES = {
    # Housing market
    "mortgage_rate_30yr":     "MORTGAGE30US",   # 30-yr fixed mortgage rate
    "housing_starts":         "HOUST",          # New housing starts (thousands)
    "building_permits":       "PERMIT",         # New building permits
    "existing_home_sales":    "EXHOSLUSM495S",  # Existing home sales
    "home_price_index_sp":    "CSUSHPISA",      # S&P/Case-Shiller HPI
    "months_supply_homes":    "MSACSR",         # Months supply of homes

    # Economic conditions
    "cpi":                    "CPIAUCSL",       # Consumer Price Index
    "unemployment_rate":      "UNRATE",         # Unemployment rate
    "fed_funds_rate":         "FEDFUNDS",       # Federal funds rate
    "gdp":                    "GDP",            # Gross Domestic Product
    "consumer_sentiment":     "UMCSENT",        # U of Michigan consumer sentiment
    "personal_income":        "PI",             # Personal income

    # Construction costs
    "ppi_construction":       "WPUIP2311001",   # Producer Price Index - construction
    "lumber_ppi":             "WPU0811",        # PPI - lumber & wood products

    # Credit conditions
    "credit_tightening":      "DRTSCILM",       # % banks tightening lending standards
    "delinquency_rate":       "DRSFRMACBS",     # Mortgage delinquency rate

    # Retail / Consumer
    "retail_sales":           "RSAFS",          # Advance retail sales
    "real_disposable_income": "DSPIC96",        # Real disposable personal income
    "cpi_shelter":            "CUSR0000SAH1",   # CPI shelter component (leads headline HPI by ~6mo)

    # ── California / Orange County specific ──────────────────────────────────
    "ca_unemployment":        "CAUR",           # California unemployment rate
    "ca_housing_permits":     "CABPPRIVSA",     # CA building permits (private)
    "la_oc_unemployment":     "LOSA106URN",     # Los Angeles-Long Beach-Anaheim MSA unemployment
    "ca_home_price_index":    "CASTHPI",        # California all-transactions HPI (FHFA)
    "la_oc_hpi":              "ATNHPIUS31084Q", # Anaheim-Santa Ana-Irvine metro HPI
}

# ── Orange County, CA Configuration ───────────────────────────────────────────
OC_CONFIG = {
    "metro_name":      "Los Angeles-Long Beach-Anaheim, CA",
    "zillow_region":   "Los Angeles-Long Beach-Anaheim, CA",  # Zillow metro name
    "county":          "Orange County",
    "state":           "CA",

    # Major OC zip codes by city (for deal log filtering)
    "zip_codes": {
        "Anaheim":          ["92801", "92802", "92803", "92804", "92805", "92806", "92807", "92808"],
        "Santa_Ana":        ["92701", "92703", "92704", "92705", "92706", "92707"],
        "Irvine":           ["92602", "92603", "92604", "92606", "92612", "92614", "92618", "92620"],
        "Huntington_Beach": ["92646", "92647", "92648", "92649"],
        "Garden_Grove":     ["92840", "92841", "92843", "92844", "92845"],
        "Orange":           ["92856", "92857", "92859", "92861", "92862", "92863", "92864", "92865", "92866", "92867", "92868", "92869"],
        "Fullerton":        ["92831", "92832", "92833", "92835", "92836", "92837", "92838"],
        "Costa_Mesa":       ["92626", "92627", "92628"],
        "Westminster":      ["92683", "92684"],
        "Buena_Park":       ["90620", "90621", "90622", "90623"],
    },

    # OC market benchmarks (update periodically)
    "median_home_price_2024":  980000,
    "avg_days_on_market_2024": 28,
    "typical_rehab_range":     (40000, 120000),
    "typical_arv_premium":     0.08,   # avg % above purchase after rehab in OC
}

# ── Yahoo Finance Tickers ──────────────────────────────────────────────────────
YAHOO_TICKERS = {
    "sp500":         "^GSPC",    # S&P 500
    "dow":           "^DJI",     # Dow Jones
    "nasdaq":        "^IXIC",    # NASDAQ
    "oil_wti":       "CL=F",     # WTI Crude Oil
    "10yr_treasury": "^TNX",     # 10-Year Treasury Yield
    "homebuilders":  "XHB",      # SPDR Homebuilders ETF
    "financials":    "XLF",      # Financial sector ETF
}


# ── Fetch Functions ────────────────────────────────────────────────────────────

def fetch_fred_data(api_key: str) -> pd.DataFrame:
    """Pull all FRED series and merge into monthly dataframe."""
    print("📡 Fetching FRED data...")
    
    if api_key == "YOUR_FRED_API_KEY_HERE":
        print("  ⚠️  No FRED API key set. Using sample/mock data for FRED series.")
        print("     Get a free key at: https://fred.stlouisfed.org/docs/api/api_key.html")
        return _mock_fred_data()

    fred = Fred(api_key=api_key)
    frames = {}

    for name, series_id in FRED_SERIES.items():
        try:
            s = fred.get_series(series_id, observation_start=START_DATE)
            s.name = name
            frames[name] = s
            print(f"  ✅ {name} ({series_id})")
            time.sleep(0.3)  # be polite to the API
        except Exception as e:
            print(f"  ❌ {name} ({series_id}): {e}")

    df = pd.DataFrame(frames)
    df.index = pd.to_datetime(df.index)
    df = df.resample("MS").last()  # resample to month-start
    return df


def fetch_yahoo_data() -> pd.DataFrame:
    """Pull monthly OHLCV data from Yahoo Finance tickers."""
    print("\n📡 Fetching Yahoo Finance data...")
    frames = {}

    for name, ticker in YAHOO_TICKERS.items():
        try:
            raw = yf.download(ticker, start=START_DATE, end=END_DATE,
                              interval="1mo", progress=False, auto_adjust=True)
            if raw.empty:
                print(f"  ⚠️  {name} ({ticker}): no data returned")
                continue
            close = raw["Close"].squeeze()
            close.name = name
            # Monthly % change
            pct = close.pct_change()
            pct.name = f"{name}_pct_chg"
            frames[name]          = close
            frames[f"{name}_pct_chg"] = pct
            print(f"  ✅ {name} ({ticker})")
        except Exception as e:
            print(f"  ❌ {name} ({ticker}): {e}")

    if not frames:
        print("  ⚠️  No Yahoo Finance data retrieved (network may be restricted)")
        return pd.DataFrame()

    df = pd.DataFrame(frames)
    df.index = pd.to_datetime(df.index).tz_localize(None)
    # Resample to month start
    df = df.resample("MS").last()
    return df


def fetch_zillow_data() -> pd.DataFrame:
    """
    Pull Zillow Home Value Index (ZHVI):
      - National median (baseline)
      - Los Angeles-Long Beach-Anaheim metro (covers Orange County)
      - Zillow also publishes zip-level ZHVI — pulled separately below

    Zillow publishes all CSVs publicly — no API key required.
    """
    print("\n📡 Fetching Zillow ZHVI data (national + Orange County metro)...")
    url = (
        "https://files.zillowstatic.com/research/public_csvs/zhvi/"
        "Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
    )
    try:
        raw = pd.read_csv(url)
        date_cols = [c for c in raw.columns if c[:4].isdigit()]
        result_df = pd.DataFrame()

        # ── National ──────────────────────────────────────────────────────
        national = raw[raw["RegionName"] == "United States"].copy()
        if not national.empty:
            s = national[date_cols].T.squeeze()
            s.index = pd.to_datetime(s.index)
            s.name = "zhvi_national"
            s = s.resample("MS").last()
            result_df = s.to_frame()
            result_df["zhvi_national_mom_pct"] = result_df["zhvi_national"].pct_change()
            result_df["zhvi_national_yoy_pct"] = result_df["zhvi_national"].pct_change(12)
            print("  ✅ Zillow ZHVI (national)")

        # ── Orange County / LA-Anaheim Metro ──────────────────────────────
        oc_region = OC_CONFIG["zillow_region"]
        oc_row = raw[raw["RegionName"] == oc_region].copy()
        if not oc_row.empty:
            s = oc_row[date_cols].T.squeeze()
            s.index = pd.to_datetime(s.index)
            s.name = "zhvi_oc_metro"
            s = s.resample("MS").last()
            oc_df = s.to_frame()
            oc_df["zhvi_oc_mom_pct"] = oc_df["zhvi_oc_metro"].pct_change()
            oc_df["zhvi_oc_yoy_pct"] = oc_df["zhvi_oc_metro"].pct_change(12)
            # OC premium vs national (how much hotter is OC than the country?)
            if not result_df.empty:
                oc_df["zhvi_oc_vs_national"] = oc_df["zhvi_oc_metro"] / result_df["zhvi_national"]
            result_df = result_df.join(oc_df, how="outer")
            print(f"  ✅ Zillow ZHVI (OC / {oc_region})")
        else:
            print(f"  ⚠️  OC metro '{oc_region}' not found in Zillow data")
            # Try partial match
            matches = raw[raw["RegionName"].str.contains("Anaheim", na=False)]
            if not matches.empty:
                print(f"     Found alternate: {matches.iloc[0]['RegionName']}")

        return result_df

    except Exception as e:
        print(f"  ❌ Zillow ZHVI: {e}")
        return pd.DataFrame()


def fetch_zillow_zip_data(zip_codes: list = None) -> pd.DataFrame:
    """
    Pull Zillow ZHVI at the ZIP code level for specific OC zips.
    This gives hyper-local price trend data per neighborhood.
    """
    print("\n📡 Fetching Zillow ZIP-level ZHVI for Orange County...")
    url = (
        "https://files.zillowstatic.com/research/public_csvs/zhvi/"
        "Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
    )

    # Default to a sample of OC zips if none specified
    if zip_codes is None:
        zip_codes = [
            "92801",  # Anaheim
            "92705",  # Santa Ana / North Tustin
            "92612",  # Irvine
            "92648",  # Huntington Beach
            "92867",  # Orange
            "92833",  # Fullerton
            "92626",  # Costa Mesa
        ]

    try:
        raw = pd.read_csv(url, dtype={"RegionName": str})
        raw["RegionName"] = raw["RegionName"].str.zfill(5)
        date_cols = [c for c in raw.columns if c[:4].isdigit()]

        frames = {}
        for z in zip_codes:
            row = raw[raw["RegionName"] == z]
            if not row.empty:
                city = row["City"].values[0] if "City" in row.columns else z
                s = row[date_cols].T.squeeze()
                s.index = pd.to_datetime(s.index)
                col_name = f"zhvi_zip_{z}"
                s.name = col_name
                s = s.resample("MS").last()
                frames[col_name] = s
                print(f"  ✅ ZIP {z} ({city})")
            else:
                print(f"  ⚠️  ZIP {z} not found")

        if not frames:
            return pd.DataFrame()

        df = pd.DataFrame(frames)
        # OC zip average and spread (measure of neighborhood divergence)
        df["zhvi_oc_zip_avg"]    = df.mean(axis=1)
        df["zhvi_oc_zip_spread"] = df.std(axis=1)   # high spread = uneven market
        return df

    except Exception as e:
        print(f"  ❌ Zillow ZIP data: {e}")
        return pd.DataFrame()


def fetch_census_retail_sales() -> pd.DataFrame:
    """
    Census Bureau retail sales via their public API (no key required for basic use).
    Falls back to FRED retail series if Census API unavailable.
    """
    print("\n📡 Fetching Census retail sales...")
    # Use FRED retail sales as reliable fallback (already in FRED pull)
    # This function is a placeholder for city/state-level census pulls
    print("  ℹ️  Retail sales included in FRED pull (RSAFS series)")
    return pd.DataFrame()


# ── Mock Data (when no API key is provided) ────────────────────────────────────

def _mock_fred_data() -> pd.DataFrame:
    """Generate realistic-looking mock FRED data for testing."""
    dates = pd.date_range(START_DATE, END_DATE, freq="MS")
    np.random.seed(42)
    n = len(dates)

    df = pd.DataFrame(index=dates)
    df["mortgage_rate_30yr"]   = np.clip(7 - np.linspace(0, 3, n) + np.random.randn(n)*0.3, 2.5, 9)
    df["housing_starts"]       = 1200 + np.random.randn(n)*150
    df["building_permits"]     = 1300 + np.random.randn(n)*160
    df["cpi"]                  = 230 + np.linspace(0, 80, n) + np.random.randn(n)*2
    df["unemployment_rate"]    = np.clip(5 + np.random.randn(n)*1.5, 2, 15)
    df["consumer_sentiment"]   = 80 + np.random.randn(n)*10
    df["retail_sales"]         = 400000 + np.linspace(0, 100000, n) + np.random.randn(n)*5000
    df["fed_funds_rate"]       = np.clip(2 + np.random.randn(n)*1.5, 0, 5.5)
    df["lumber_ppi"]           = 300 + np.random.randn(n)*50
    df["ppi_construction"]     = 200 + np.linspace(0, 60, n) + np.random.randn(n)*5
    df["home_price_index_sp"]  = 150 + np.linspace(0, 100, n) + np.random.randn(n)*5
    df["months_supply_homes"]  = np.clip(4 + np.random.randn(n)*1, 1, 12)
    df["delinquency_rate"]     = np.clip(2 + np.random.randn(n)*0.5, 0.5, 10)
    df["credit_tightening"]    = np.random.randn(n)*10
    df["personal_income"]      = 15000 + np.linspace(0, 5000, n) + np.random.randn(n)*200
    df["real_disposable_income"]= 14000 + np.linspace(0, 4000, n) + np.random.randn(n)*200
    df["gdp"]                  = 18000 + np.linspace(0, 8000, n) + np.random.randn(n)*300
    df["existing_home_sales"]  = 5000 + np.random.randn(n)*500
    return df


# ── Merge & Feature Engineering ───────────────────────────────────────────────

def build_feature_set(fred_df, yahoo_df, zillow_df, zillow_zip_df=None) -> pd.DataFrame:
    """
    Merge all sources and engineer lagged features.
    Lags matter because macro data affects housing with a delay.
    OC-specific features added for local market sensitivity.
    """
    print("\n🔧 Building feature set...")

    # Align all to month-start index
    dfs = [d for d in [fred_df, yahoo_df, zillow_df] if not d.empty]
    if zillow_zip_df is not None and not zillow_zip_df.empty:
        dfs.append(zillow_zip_df)

    merged = dfs[0]
    for d in dfs[1:]:
        merged = merged.join(d, how="outer")

    merged = merged.sort_index()
    merged = merged[merged.index >= START_DATE]

    # ── Lag Features (1, 3, 6, 12 months) ──────────────────────────────────
    lag_cols = [
        # National macro
        "mortgage_rate_30yr", "sp500", "oil_wti",
        "cpi", "unemployment_rate", "housing_starts",
        "consumer_sentiment", "lumber_ppi", "zhvi_national",
        "fed_funds_rate", "months_supply_homes",
        # OC / California specific
        "ca_unemployment", "la_oc_unemployment",
        "ca_home_price_index", "la_oc_hpi",
        "zhvi_oc_metro", "zhvi_oc_zip_avg",
    ]
    for col in lag_cols:
        if col in merged.columns:
            for lag in [1, 3, 6, 12]:
                merged[f"{col}_lag{lag}"] = merged[col].shift(lag)

    # ── Rolling Averages ────────────────────────────────────────────────────
    for col in ["mortgage_rate_30yr", "sp500", "oil_wti",
                "zhvi_oc_metro", "ca_unemployment", "la_oc_unemployment"]:
        if col in merged.columns:
            merged[f"{col}_ma3"]  = merged[col].rolling(3).mean()
            merged[f"{col}_ma12"] = merged[col].rolling(12).mean()

    # ── Derived Indicators ──────────────────────────────────────────────────
    if "mortgage_rate_30yr" in merged.columns and "cpi" in merged.columns:
        merged["real_mortgage_rate"] = merged["mortgage_rate_30yr"] - merged["cpi"].pct_change(12) * 100

    if "sp500" in merged.columns:
        merged["sp500_52w_high"] = merged["sp500"].rolling(12).max()
        merged["sp500_pct_from_high"] = (merged["sp500"] / merged["sp500_52w_high"]) - 1

    # OC affordability index: lower = less affordable = harder to flip
    if "zhvi_oc_metro" in merged.columns and "mortgage_rate_30yr" in merged.columns:
        # Rough monthly payment on OC median home at 20% down
        merged["oc_monthly_payment_est"] = (
            merged["zhvi_oc_metro"] * 0.80 *
            (merged["mortgage_rate_30yr"] / 100 / 12) /
            (1 - (1 + merged["mortgage_rate_30yr"] / 100 / 12) ** -360)
        )

    # OC vs national price momentum — when OC outpaces national, margins compress
    if "zhvi_oc_yoy_pct" in merged.columns and "zhvi_national_yoy_pct" in merged.columns:
        merged["oc_price_momentum_vs_national"] = (
            merged["zhvi_oc_yoy_pct"] - merged["zhvi_national_yoy_pct"]
        )

    # CA vs national unemployment spread — local labor market health
    if "ca_unemployment" in merged.columns and "unemployment_rate" in merged.columns:
        merged["ca_vs_national_unemployment"] = (
            merged["ca_unemployment"] - merged["unemployment_rate"]
        )

    # ── Mortgage Rate Volatility (3mo rolling std) ─────────────────────────
    # High volatility = buyers freeze = harder to exit a flip
    if "mortgage_rate_30yr" in merged.columns:
        merged["mortgage_rate_volatility"] = merged["mortgage_rate_30yr"].rolling(3).std()

    # ── CPI Shelter vs Headline CPI ─────────────────────────────────────────
    # When shelter runs hotter than headline, ARVs accelerate
    if "cpi_shelter" in merged.columns and "cpi" in merged.columns:
        merged["cpi_shelter_vs_headline"] = (
            merged["cpi_shelter"].pct_change(12) - merged["cpi"].pct_change(12)
        ) * 100

    # ── Season / Time Features ──────────────────────────────────────────────
    merged["month"]        = merged.index.month
    merged["quarter"]      = merged.index.quarter
    merged["is_spring"]    = merged["month"].isin([3, 4, 5]).astype(int)
    merged["is_summer"]    = merged["month"].isin([6, 7, 8]).astype(int)

    print(f"  ✅ Feature set shape: {merged.shape}")
    print(f"  ✅ Date range: {merged.index.min().date()} → {merged.index.max().date()}")
    print(f"  ✅ Features: {list(merged.columns)[:10]}... (and {len(merged.columns)-10} more)")

    return merged


# ── Deal Log Template ──────────────────────────────────────────────────────────

def create_deal_log_template() -> pd.DataFrame:
    """
    Template for logging your actual fix & flip deals.
    Updated for Orange County, CA market with OC-specific fields.
    Once you have deal history, this gets joined to macro features
    by the deal's purchase date → enabling profit prediction.
    """
    template = pd.DataFrame({
        "deal_id":            ["DEAL_001"],
        "address":            ["123 Main St, Anaheim, CA 92801"],
        "city":               ["Anaheim"],
        "zip_code":           ["92801"],
        "county":             ["Orange"],
        "state":              ["CA"],
        "purchase_date":      ["2024-01-15"],
        "sale_date":          ["2024-05-30"],
        "purchase_price":     [750000],     # OC realistic price range
        "rehab_cost":         [65000],
        "holding_months":     [4],
        "sale_price":         [925000],
        "closing_costs_buy":  [8000],
        "closing_costs_sell": [18000],      # ~2% of sale in CA
        "carrying_costs":     [12000],      # OC property taxes, insurance, utilities
        "agent_commission":   [27750],      # ~3% of sale price
        "profit":             [44250],      # sale - all costs
        "profit_margin_pct":  [0.054],      # profit / (purchase + rehab)
        "arv":                [925000],     # After Repair Value
        "arv_accuracy_pct":   [1.00],       # actual sale / your ARV estimate
        "bedrooms":           [3],
        "bathrooms":          [2],
        "sqft":               [1600],
        "lot_sqft":           [6000],
        "year_built":         [1962],
        "property_type":      ["SFR"],      # SFR, Duplex, Condo, Townhouse
        "condition_at_buy":   ["Fair"],     # Excellent, Good, Fair, Poor
        "school_district":    ["Anaheim Union"],
        "days_on_market":     [18],         # how long it took to sell after listing
        "cash_or_financed":   ["Cash"],     # Cash deal vs financed purchase
        "notes":              ["Kitchen/bath full remodel, new HVAC"],
    })
    return template


# ── Main ───────────────────────────────────────────────────────────────────────

def run_pipeline():
    print("=" * 60)
    print("  Fix & Flip Profit Forecasting — Data Pipeline")
    print(f"  📍 Market: {OC_CONFIG['county']}, {OC_CONFIG['state']}")
    print("=" * 60)

    fred_df        = fetch_fred_data(FRED_API_KEY)
    yahoo_df       = fetch_yahoo_data()
    zillow_df      = fetch_zillow_data()
    zillow_zip_df  = fetch_zillow_zip_data()   # OC zip-level ZHVI

    features = build_feature_set(fred_df, yahoo_df, zillow_df, zillow_zip_df)

    # Save outputs
    features.to_csv(f"{OUTPUT_DIR}/macro_features.csv")
    fred_df.to_csv(f"{OUTPUT_DIR}/fred_raw.csv")
    yahoo_df.to_csv(f"{OUTPUT_DIR}/yahoo_raw.csv")
    if not zillow_df.empty:
        zillow_df.to_csv(f"{OUTPUT_DIR}/zillow_raw.csv")
    if zillow_zip_df is not None and not zillow_zip_df.empty:
        zillow_zip_df.to_csv(f"{OUTPUT_DIR}/zillow_oc_zip_raw.csv")

    deal_log = create_deal_log_template()
    deal_log.to_csv(f"{OUTPUT_DIR}/deal_log_template.csv", index=False)

    print(f"\n✅ Pipeline complete. Files saved to /{OUTPUT_DIR}/")
    print("   📄 macro_features.csv      — merged feature set for modeling")
    print("   📄 fred_raw.csv            — raw FRED series (incl. CA/OC)")
    print("   📄 yahoo_raw.csv           — raw Yahoo Finance data")
    print("   📄 zillow_raw.csv          — Zillow ZHVI (national + OC metro)")
    print("   📄 zillow_oc_zip_raw.csv   — Zillow ZHVI by OC zip code")
    print("   📄 deal_log_template.csv   — log your OC deals here!")
    print("\n⏭️  Next step: Run model.py to train the profit forecaster")

    return features, deal_log


if __name__ == "__main__":
    features, deal_log = run_pipeline()
    print("\n📊 Feature preview:")
    print(features.tail(3).to_string())
