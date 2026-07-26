# Data Strategy

## 1. Overview

The project uses a **two‑source approach**: real public datasets for training a credible baseline forecasting model, and a synthetic data generator for validating the decision‑impact simulator. This combination is deliberate — real data proves the ML is genuine, synthetic data proves the simulator works.

## 2. Public Datasets

### 2.1 Rossmann Store Sales (Kaggle)

| Property | Value |
|----------|-------|
| Source | [Kaggle – Rossmann Store Sales](https://www.kaggle.com/c/rossmann-store-sales) |
| Granularity | Daily per store |
| Size | ~1 M rows, 1,115 stores |
| Key columns | `Date`, `Store`, `Sales`, `Promo`, `StateHoliday`, `SchoolHoliday`, `StoreType`, `Assortment` |
| Lever coverage | **Promotions** (promo flag) |
| Notes | Merged with `store.csv` for store metadata (type, assortment, competition distance). |

### 2.2 Walmart Recruiting — Store Sales Forecasting (Kaggle)

| Property | Value |
|----------|-------|
| Source | [Kaggle – Walmart Sales Forecasting](https://www.kaggle.com/c/walmart-recruiting-store-sales-forecasting) |
| Granularity | Weekly per store‑department |
| Size | ~420 K rows, 45 stores |
| Key columns | `Store`, `Dept`, `Date`, `Weekly_Sales`, `IsHoliday`, `Type`, `Size` |
| Lever coverage | **Marketing** (MarkDown1–5 from `features.csv`) |
| Notes | Enriched with `features.csv` (markdowns, CPI, unemployment, fuel price). Weekly sales expanded to daily by dividing by 7 in the pipeline. |

### 2.3 UCI Online Retail II (UCI ML Repository)

| Property | Value |
|----------|-------|
| Source | [UCI ML Repository – Online Retail II](https://archive.ics.uci.edu/ml/datasets/Online+Retail+II) |
| Granularity | Transaction‑level |
| Size | ~1 M transactions |
| Key columns | `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `Price`, `Customer ID`, `Country` |
| Lever coverage | **Price** (unit price variation across invoices) |
| Notes | Filtered for positive quantities. Aggregated to daily per country. Revenue = Quantity × Price. |

## 3. Unified Schema

All datasets are mapped to a common 10‑column schema by `data_pipeline.py`:

```
date            — datetime (YYYY-MM-DD)
store_id        — string identifier (e.g., "1", "uci_United Kingdom", "syn_001")
sales           — float, daily revenue
price           — float, average unit price (NaN if not available)
promo_flag      — int (0/1), promotion active (NaN if not available)
marketing_spend — float, daily marketing/markdown spend (NaN if not available)
staff_count     — int, number of staff on duty (NaN if not available)
holiday_flag    — int (0/1), public/school holiday
region          — string, store type or geographic region
source          — string, one of: "rossmann", "walmart", "uci", "synthetic"
```

### Column Availability by Source

| Column | Rossmann | Walmart | UCI | Synthetic |
|--------|----------|---------|-----|-----------|
| date | ✅ | ✅ | ✅ | ✅ |
| store_id | ✅ | ✅ | ✅ | ✅ |
| sales | ✅ | ✅ | ✅ | ✅ |
| price | ❌ | ❌ | ✅ | ✅ |
| promo_flag | ✅ | ❌ | ❌ | ✅ |
| marketing_spend | ❌ | ✅ | ❌ | ✅ |
| staff_count | ❌ | ❌ | ❌ | ✅ |
| holiday_flag | ✅ | ✅ | ❌ | ✅ |
| region | ✅ | ✅ | ✅ | ✅ |

## 4. Synthetic Data Generator

### 4.1 Purpose
- **Validation**: Only way to verify the decision‑impact simulator — we know the true parameters and can check that the model recovers them.
- **Demo**: Produces clean, complete data for all levers, enabling end‑to‑end demo without NaN columns.
- **Honesty**: Impact coefficients are calibrated from published retail economics, not learned causally from Kaggle data. This is stated upfront.

### 4.2 Generator Design (in `data_pipeline.py`)

```python
generate_synthetic(num_days=365, num_stores=50, start_date="2020-01-01", seed=42)
```

**Per‑store generation logic:**
1. Draw `base_sales` from `Gamma(shape=2.0, scale=1000.0)` — ensures store‑to‑store variability.
2. For each day:
   - `promo` = Bernoulli(0.2)
   - `sales = base_sales × Gamma(1.0, 1.0) × (1.15 if promo else 1.0)`
   - `price` = Uniform(5, 100)
   - `marketing_spend` = Normal(5000, 1500)
   - `staff_count` = Poisson(20)
   - `holiday_flag` = Bernoulli(0.05)
   - `region` = random choice from [North, South, East, West]
3. Output: DataFrame with all unified columns, `source = "synthetic"`.

### 4.3 Tunable Parameters for Simulator Validation

| Parameter | Default | Range | Source |
|-----------|---------|-------|--------|
| Price elasticity | −1.2 | −0.5 to −2.0 | Retail economics literature |
| Marketing max lift | 0.30 (30 %) | 0.1 to 0.5 | Diminishing‑returns models |
| Marketing saturation constant `k` | 0.0005 | 0.0001 to 0.001 | Calibrated |
| Staff productivity (units/employee) | 50 | 20 to 100 | Industry benchmarks |
| Understaffing penalty threshold | 15 employees | 5 to 25 | Configurable |

## 5. Data Pipeline

### 5.1 Pipeline Steps

```
1. Download & extract raw datasets
   └── Rossmann: unzip rossmann-store-sales.zip
   └── Walmart: unzip walmart_cleaned.csv.zip
   └── UCI: unzip online_retail_II.csv.zip

2. Load & transform each dataset → unified schema
   └── load_rossmann()  → merge with store.csv, map columns
   └── load_walmart()   → enrich with features.csv markdowns, expand weekly → daily
   └── load_uci()       → filter positive quantities, aggregate to daily per country
   └── generate_synthetic() → produce from tunable distributions

3. Merge all DataFrames → sort by (source, store_id, date)

4. Output → final_dataset.csv
```

### 5.2 Running the Pipeline

```bash
cd AI-Digital-Twin-For-Small-Business/
python data_pipeline.py
```

**Output**: `final_dataset.csv` in the project root.

### 5.3 Data Quality Checks
- Remove duplicate (store_id, date) pairs within each source.
- Assert `sales >= 0`.
- Assert `date` is a valid datetime.
- Log null counts per column per source (printed to stdout).

## 6. Storage & Versioning

| Item | Location | Version Control |
|------|----------|-----------------|
| Raw zip files | `AI-Digital-Twin-For-Small-Business/` (git‑ignored) | Manual download / DVC (free) |
| Pipeline script | `data_pipeline.py` | Git |
| Final merged CSV | `final_dataset.csv` (git‑ignored) | Regenerated by running pipeline |
| Database tables | Postgres (Supabase) or SQLite | Schema tracked in `docs/API_SPEC.yaml` |

### Database Schema (for production use)

```sql
CREATE TABLE businesses (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    region      TEXT,
    config      JSONB   -- elasticity, marketing params, staffing params
);

CREATE TABLE historical_data (
    id              SERIAL PRIMARY KEY,
    business_id     TEXT REFERENCES businesses(id),
    date            DATE NOT NULL,
    sales           FLOAT,
    price           FLOAT,
    promo_flag      INT,
    marketing_spend FLOAT,
    staff_count     INT,
    holiday_flag    INT,
    source          TEXT
);

CREATE TABLE forecast_cache (
    id              SERIAL PRIMARY KEY,
    business_id     TEXT REFERENCES businesses(id),
    created_at      TIMESTAMP DEFAULT NOW(),
    horizon_days    INT,
    forecast_data   JSONB
);
```

## 7. Optional Enrichment (Stretch Goals)

- **Holiday calendars**: Python `holidays` library for country‑specific holidays.
- **Weather data**: Open‑Meteo API (free) for temperature/precipitation features.
- **Economic indicators**: FRED API (free) for CPI, unemployment.
