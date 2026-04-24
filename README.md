# Fix & Flip Profit Forecasting Pipeline

A data pipeline and ML model that pulls public macro data to forecast
profit margins on fix & flip real estate deals.

---

## 📁 Files

| File | Purpose |
|------|---------|
| `pipeline.py` | Pulls & merges all public data sources |
| `model.py` | Trains profit margin predictor |
| `data/macro_features.csv` | Output: merged feature set |
| `data/deal_log_template.csv` | Fill this with your real deals |

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install fredapi yfinance pandas-datareader scikit-learn
```

### 2. Get a free FRED API key
- Go to: https://fred.stlouisfed.org/docs/api/api_key.html
- Sign up and copy your key
- Set as environment variable:
```bash
export FRED_API_KEY="your_key_here"
```

### 3. Run the pipeline
```bash
python pipeline.py
```

### 4. Log your deals
- Open `data/deal_log_template.csv`
- Add a row for every completed deal
- Include: purchase price, rehab cost, sale price, dates

### 5. Train the model
```bash
python model.py
```

---

## 📊 Data Sources

| Source | Data | API Key? |
|--------|------|----------|
| FRED | Mortgage rates, CPI, unemployment, housing starts | Free (required) |
| Yahoo Finance | S&P 500, oil, indices, homebuilder ETF | None |
| Zillow Research | Home Value Index (ZHVI) | None |
| Census Bureau | Retail sales, building permits | None |

---

## 🔮 Features Used to Predict Profit

**Macro conditions:**
- 30-year mortgage rate (and 1/3/6/12-month lags)
- S&P 500 level and % change
- Oil prices
- CPI / inflation
- Unemployment rate
- Consumer sentiment
- Housing starts & building permits
- Lumber PPI (construction costs)
- Fed funds rate
- Months supply of homes (inventory)

**Deal-specific:**
- Purchase price
- Rehab cost
- Property size (sqft, beds, baths)
- Year built
- Planned holding period

---

## ⏭️ Roadmap / Next Steps

- [ ] Add zip-code level Zillow data for local market signals
- [ ] Add contractor cost tracking
- [ ] Build a Streamlit dashboard for deal scoring
- [ ] Integrate MLS data via a realtor partner
- [ ] Add neighborhood-level crime / school rating features
