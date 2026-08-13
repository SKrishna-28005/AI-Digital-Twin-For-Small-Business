# Forecasting Engine Specification

## 1. Overview

The forecasting engine provides **baseline sales predictions** — what sales would be if no decision changes are made. This baseline is then adjusted by the decision‑impact simulator. Models evaluated: **XGBoost** (primary, highest accuracy $R^2 = 0.8892$), **LightGBM** (secondary fast baseline $R^2 = 0.7977$), and **Prophet** (interpretable additive baseline). For full benchmark tables and latency analysis, see [MODEL_COMPARISON.md](file:///d:/Project%201/AI-Digital-Twin-For-Small-Business/docs/forecasting/MODEL_COMPARISON.md).

## 2. Model Selection Rationale

| Model | Pros | Cons |
|-------|------|------|
| **XGBoost (Primary)** | Highest empirical accuracy ($R^2 = 0.8892$, RMSE 1,363.56), robust histogram splitting (`tree_method="hist"`) | Marginally slower training than LightGBM |
| **LightGBM** | Fast training, handles mixed features well, strong accuracy ($R^2 = 0.7977$) | Requires manual feature engineering |
| **Prophet** | Built‑in seasonality decomposition, interpretable components, minimal tuning | Univariate, underperforms on complex tabular data |
| ~~LSTM~~ | ~~Can capture long sequences~~ | ~~Fragile on this data size, slow, hard to explain~~ |

**Decision**: XGBoost as primary engine; LightGBM and Prophet as comparison baselines.

## 3. Feature Engineering

### 3.1 Time Features
| Feature | Description | Type |
|---------|-------------|------|
| `day_of_week` | 0 (Mon) – 6 (Sun) | Categorical (one‑hot or ordinal) |
| `day_of_month` | 1 – 31 | Numerical |
| `month` | 1 – 12 | Categorical |
| `week_of_year` | 1 – 52 | Numerical |
| `is_weekend` | Sat/Sun flag | Binary |
| `is_month_start` | First day of month | Binary |
| `is_month_end` | Last day of month | Binary |
| `quarter` | 1 – 4 | Categorical |

### 3.2 Lag Features
| Feature | Description |
|---------|-------------|
| `lag_1` | Sales 1 day ago |
| `lag_7` | Sales 7 days ago |
| `lag_14` | Sales 14 days ago |
| `lag_28` | Sales 28 days ago |
| `lag_365` | Sales 1 year ago (if available) |

### 3.3 Rolling Window Features
| Feature | Description |
|---------|-------------|
| `rolling_mean_7` | 7‑day rolling average of sales |
| `rolling_mean_14` | 14‑day rolling average |
| `rolling_mean_28` | 28‑day rolling average |
| `rolling_std_7` | 7‑day rolling standard deviation |
| `rolling_std_28` | 28‑day rolling standard deviation |
| `ewm_mean_7` | Exponentially weighted mean (span=7) |

### 3.4 External Features
| Feature | Source | Type |
|---------|--------|------|
| `promo_flag` | Dataset | Binary |
| `holiday_flag` | Dataset / `holidays` library | Binary |
| `marketing_spend` | Dataset (Walmart markdowns) | Numerical |
| `store_type` | Dataset (encoded) | Categorical |

### 3.5 Derived Features
| Feature | Formula |
|---------|---------|
| `sales_momentum` | `lag_1 - lag_7` |
| `promo_streak` | Consecutive days with promo=1 |
| `days_since_holiday` | Days since last holiday_flag=1 |

## 4. Training Pipeline

### 4.1 Data Split Strategy

```
├── Training set:   First 70% of dates (chronological)
├── Validation set:  Next 15% of dates
└── Test set:        Last 15% of dates
```

**Important**: Split is strictly chronological to avoid data leakage. No random splitting.

### 4.2 LightGBM Configuration

```python
lgb_params = {
    "objective": "regression",
    "metric": "rmse",
    "boosting_type": "gbdt",
    "num_leaves": 127,
    "learning_rate": 0.05,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.8,
    "bagging_freq": 5,
    "verbose": -1,
    "n_estimators": 1000,
    "early_stopping_rounds": 50,
}
```

**Cross‑validation**: Time‑series split (5 folds, expanding window) for hyper‑parameter tuning.

### 4.3 Prophet Configuration

```python
prophet_model = Prophet(
    yearly_seasonality=True,
    weekly_seasonality=True,
    daily_seasonality=False,
    changepoint_prior_scale=0.05,
)
# Add regressors if available:
prophet_model.add_regressor("promo_flag")
prophet_model.add_regressor("holiday_flag")
```

### 4.4 Training Workflow

```
1. Load final_dataset.csv
2. Filter to a single source/store for per-store models (or train global model with store_id as feature)
3. Generate features (lags, rolling, time)
4. Drop rows with NaN from lag creation
5. Split train/val/test chronologically
6. Train LightGBM with early stopping on validation RMSE
7. Train Prophet on (ds, y) format
8. Evaluate both on test set
9. Save models to disk (joblib for LightGBM, pickle for Prophet)
```

## 5. Evaluation Metrics

| Metric | Formula | Target |
|--------|---------|--------|
| **MAPE** | `mean(|actual − predicted| / actual) × 100` | ≤ 10 % |
| **RMSE** | `sqrt(mean((actual − predicted)²))` | Lower than naïve |
| **MAE** | `mean(|actual − predicted|)` | Supplementary |
| **R²** | `1 − SS_res / SS_tot` | > 0.85 |

### Baseline Comparisons

| Baseline | Description |
|----------|-------------|
| **Naïve (last value)** | Predict tomorrow's sales = today's sales |
| **Seasonal naïve** | Predict = same day last week |
| **Moving average (7‑day)** | Predict = mean of last 7 days |

**Success**: LightGBM MAPE beats seasonal naïve MAPE by ≥ 15 percentage points.

## 6. Inference

### 6.1 Single‑Store Forecast

```python
def forecast(store_id: str, horizon_days: int = 30) -> list[dict]:
    """
    Returns a list of { date, predicted_sales, lower_bound, upper_bound }
    for the next `horizon_days` days.
    """
```

### 6.2 Confidence Intervals
- LightGBM: Use residual distribution from validation set to compute ± 1σ and ± 2σ bands.
- Prophet: Built‑in `yhat_lower` and `yhat_upper`.

### 6.3 Performance Target
- Inference time: < 500 ms per store for a 30‑day horizon.

## 7. Model Persistence

| Artifact | Format | Location |
|----------|--------|----------|
| LightGBM model | `.joblib` | `models/lgb_{store_id}.joblib` |
| Prophet model | `.pkl` | `models/prophet_{store_id}.pkl` |
| Feature metadata | `.json` | `models/features_{store_id}.json` |
| Evaluation report | `.json` | `models/eval_{store_id}.json` |

## 8. Explainability (Stretch Goal)

- **SHAP values** on the LightGBM model to show which features drove a particular forecast.
- **Prophet decomposition** plot showing trend, weekly seasonality, yearly seasonality, and regressor effects.
- Both can be exposed via an `/api/explain/{store_id}` endpoint and rendered in the dashboard.
