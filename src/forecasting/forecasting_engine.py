import os
import json
import hashlib
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from scipy import stats
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

try:
    from src.data.feature_engineering import create_features
except ImportError:
    from feature_engineering import create_features

PACKAGE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(PACKAGE_DIR, "..", ".."))
MODELS_DIR = os.path.join(PROJECT_ROOT, "models")
os.makedirs(MODELS_DIR, exist_ok=True)

FEATURE_COLS = [
    "day_of_week", "day_of_month", "month", "week_of_year", "is_weekend",
    "is_month_start", "is_month_end", "quarter",
    "lag_1", "lag_7", "lag_14", "lag_28",
    "rolling_mean_7", "rolling_mean_14", "rolling_mean_28",
    "rolling_std_7", "rolling_std_28", "ewm_mean_7",
    "promo_flag", "holiday_flag", "marketing_spend", "price", "staff_count",
    "sales_momentum", "promo_streak", "source"
]
TARGET_COL = "sales"

# Deterministic integer encoding of data-source, matched at inference time.
# Matches the values stored in metrics_summary.json / the raw features.csv `source` column.
SOURCE_ENCODING = {"rossmann": 0, "walmart": 1, "uci": 2, "synthetic": 3}


def calculate_metrics(y_true, y_pred):
    """Compute MAPE, WMAPE, RMSE, MAE, and R^2 evaluation metrics.

    MAPE is kept for backward compatibility but is unstable when the target
    contains near-zero/small values (different data sources use different
    sales scales). WMAPE (weighted MAPE) is scale-free and reported alongside
    it as the primary accuracy metric.
    """
    y_true = np.array(y_true, dtype=float)
    y_pred = np.array(y_pred, dtype=float)

    # Avoid zero division in MAPE
    denom = np.where(np.abs(y_true) == 0, 1e-5, np.abs(y_true))
    mape = np.mean(np.abs((y_true - y_pred) / denom)) * 100.0

    # Weighted MAPE: sum|err| / sum|true|, robust to scale and near-zero values
    abs_total = np.sum(np.abs(y_true))
    wmape = np.sum(np.abs(y_true - y_pred)) / abs_total * 100.0 if abs_total > 0 else 0.0

    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))

    return {
        "MAPE": round(mape, 2),
        "WMAPE": round(wmape, 2),
        "RMSE": round(rmse, 2),
        "MAE": round(mae, 2),
        "R2": round(r2, 4)
    }


def split_chronological(df, train_pct=0.70, val_pct=0.15):
    """Chronologically split dataset into Train, Validation, and Test sets.

    The split is performed per (source, store_id) group (or on the whole
    dataset when those columns are absent) so that every store keeps a
    strictly time-ordered 70/15/15 split of its own history. This prevents
    cross-store leakage and avoids the scale-mixing produced by a single
    global date cut when sources span different date ranges.
    """
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])

    group_cols = [c for c in ["source", "store_id"] if c in df.columns]
    if not group_cols:
        df["__grp"] = 0
        group_cols = ["__grp"]

    train_parts, val_parts, test_parts = [], [], []
    for _, grp in df.groupby(group_cols, sort=False):
        grp = grp.sort_values("date")
        dates = grp["date"].drop_duplicates().values
        n_dates = len(dates)
        if n_dates == 0:
            continue
        train_end = min(max(1, int(n_dates * train_pct)), n_dates)
        val_end = min(max(train_end, int(n_dates * (train_pct + val_pct))), n_dates)

        if train_end >= n_dates:
            train_parts.append(grp)
            continue

        train_parts.append(grp[grp["date"].isin(dates[:train_end])])
        val_parts.append(grp[grp["date"].isin(dates[train_end:val_end])])
        test_parts.append(grp[grp["date"].isin(dates[val_end:])])

    train_df = pd.concat(train_parts, ignore_index=True).drop(columns=["__grp"], errors="ignore")
    val_df = pd.concat(val_parts, ignore_index=True).drop(columns=["__grp"], errors="ignore")
    test_df = pd.concat(test_parts, ignore_index=True).drop(columns=["__grp"], errors="ignore")

    return train_df.sort_values("date").reset_index(drop=True), \
        val_df.sort_values("date").reset_index(drop=True), \
        test_df.sort_values("date").reset_index(drop=True)


def train_xgboost(train_df, val_df, test_df):
    """Train XGBoost Regressor (Best Model) with early stopping."""
    X_train, y_train = train_df[FEATURE_COLS], train_df[TARGET_COL]
    X_val, y_val = val_df[FEATURE_COLS], val_df[TARGET_COL]
    X_test, y_test = test_df[FEATURE_COLS], test_df[TARGET_COL]

    model = xgb.XGBRegressor(
        n_estimators=1000,
        learning_rate=0.05,
        max_depth=8,
        subsample=0.8,
        colsample_bytree=0.8,
        early_stopping_rounds=50,
        random_state=42,
        n_jobs=-1,
        tree_method="hist"
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        verbose=True
    )

    y_pred = model.predict(X_test)
    metrics = calculate_metrics(y_test, y_pred)

    model_path = os.path.join(MODELS_DIR, "xgb_model.joblib")
    joblib.dump(model, model_path)
    print(f"[XGBoost Best Model] Saved model to {model_path}")
    global _CACHED_MODEL
    _CACHED_MODEL = model

    return model, metrics, y_pred


def evaluate_naive_baselines(test_df):
    """Evaluate Naive (last value), Seasonal Naive (7-day), and 7-day MA."""
    y_true = test_df[TARGET_COL].values

    # Naive Last Value
    y_naive = test_df["lag_1"].values
    metrics_naive = calculate_metrics(y_true, y_naive)

    # Seasonal Naive (7-day)
    y_snaive = test_df["lag_7"].values
    metrics_snaive = calculate_metrics(y_true, y_snaive)

    # 7-day Moving Average
    y_ma7 = test_df["rolling_mean_7"].values
    metrics_ma7 = calculate_metrics(y_true, y_ma7)

    return {
        "Naive_LastValue": metrics_naive,
        "Seasonal_Naive_7D": metrics_snaive,
        "MovingAverage_7D": metrics_ma7
    }


def _z_score(confidence):
    """Two-tailed Z critical value for the requested confidence level."""
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")
    return float(stats.norm.ppf((1.0 + confidence) / 2.0))


def _error_band_fraction(recent_mean):
    """Proportional error scale for the confidence band.

    Uses the model's documented WMAPE from metrics_summary.json (residual
    size as a fraction of sales). Falls back to 15% of sales when the
    metrics are unavailable. A per-day absolute sigma can still be forced
    through the `forecast(..., sigma=...)` parameter.
    """
    summary_path = os.path.join(MODELS_DIR, "metrics_summary.json")
    if os.path.exists(summary_path):
        try:
            with open(summary_path) as f:
                summary = json.load(f)
            wmape = summary.get("XGBoost", {}).get("WMAPE")
            if isinstance(wmape, (int, float)) and 0 < wmape < 100:
                return float(wmape) / 100.0
        except (OSError, ValueError):
            pass
    return 0.15


_CACHED_MODEL = None
_STORE_HISTORY_CACHE = {}


def _get_cached_model():
    """Return in-memory cached XGBoost model or load from disk once."""
    global _CACHED_MODEL
    if _CACHED_MODEL is None:
        xgb_path = os.path.join(MODELS_DIR, "xgb_model.joblib")
        if os.path.exists(xgb_path):
            _CACHED_MODEL = joblib.load(xgb_path)
        else:
            raise FileNotFoundError(f"XGBoost model file ({xgb_path}) not found. Train the model first.")
    return _CACHED_MODEL


def _load_store_history(store_id, num_days=365):
    """Return (history_df, last_date, source_code) for a store with in-memory caching.

    Uses the store's real history from features.csv when available; otherwise
    generates a deterministic synthetic history for the store id so that any
    business (e.g. the demo businesses) can be forecast. Caches the result in memory
    to avoid repeated disk reads of large CSVs.
    """
    if store_id in _STORE_HISTORY_CACHE:
        return _STORE_HISTORY_CACHE[store_id]

    levers = ["promo_flag", "holiday_flag", "marketing_spend", "price", "staff_count"]
    cols = ["date", "sales", "source", "promo_streak"] + levers
    features_csv = os.path.join(PROJECT_ROOT, "features.csv")

    if os.path.exists(features_csv):
        df = pd.read_csv(
            features_csv, low_memory=False, dtype={"store_id": str},
            usecols=["store_id"] + cols,
        )
        sub = df[df["store_id"] == store_id].sort_values("date")
        if len(sub) > 0:
            keep = [c for c in cols if c in sub.columns]
            history = sub[keep].copy()
            history["date"] = pd.to_datetime(history["date"])
            src = str(sub["source"].iloc[-1])
            res = (
                history.reset_index(drop=True),
                history["date"].max(),
                int(SOURCE_ENCODING.get(src, SOURCE_ENCODING["synthetic"])),
            )
            _STORE_HISTORY_CACHE[store_id] = res
            return res

    from src.data.data_pipeline import generate_synthetic
    from src.data.feature_engineering import create_features

    rng_seed = int.from_bytes(hashlib.md5(str(store_id).encode()).digest()[:4], "big")
    synth = generate_synthetic(num_days=num_days, num_stores=1, start_date="2020-01-01", seed=rng_seed)
    synth["store_id"] = store_id
    history = create_features(synth, drop_na=True).sort_values("date").reset_index(drop=True)
    keep = [c for c in cols if c in history.columns]
    res = (
        history[keep].reset_index(drop=True),
        history["date"].max(),
        int(SOURCE_ENCODING["synthetic"]),
    )
    _STORE_HISTORY_CACHE[store_id] = res
    return res


def _build_feature_row(date, sales_hist, levers, promo_streak, source_code):
    """Rebuild the model's feature vector for one forecast day.

    Matches the semantics in src/data/feature_engineering.py: rolling/EWM
    statistics are computed on the most recent prior days (excluding the
    forecast day itself) and lag values read from the appended sales history.
    """
    n = len(sales_hist)
    lag = {}
    for k in [1, 7, 14, 28]:
        lag[k] = float(sales_hist[-k]) if n >= k else (float(sales_hist[0]) if n > 0 else 0.0)

    row = {
        "day_of_week": int(date.dayofweek),
        "day_of_month": int(date.day),
        "month": int(date.month),
        "week_of_year": int(date.isocalendar().week),
        "is_weekend": int(date.dayofweek in (5, 6)),
        "is_month_start": int(date.is_month_start),
        "is_month_end": int(date.is_month_end),
        "quarter": int(date.quarter),
        "lag_1": lag[1],
        "lag_7": lag[7],
        "lag_14": lag[14],
        "lag_28": lag[28],
        "sales_momentum": lag[1] - lag[7],
    }

    for w in [7, 14, 28]:
        window = np.array(sales_hist[-w:]) if n > 0 else np.array([])
        row[f"rolling_mean_{w}"] = float(window.mean()) if window.size else 0.0

    for w in [7, 28]:
        window = np.array(sales_hist[-w:]) if n > 0 else np.array([])
        row[f"rolling_std_{w}"] = float(window.std(ddof=1)) if window.size >= 2 else 0.0

    if n > 0:
        s_arr = np.array(sales_hist, dtype=float)
        # Vectorized EWM with span=7 matching pandas alpha=2/(7+1)=0.25
        w_exp = (1.0 - 0.25) ** np.arange(len(s_arr))[::-1]
        row["ewm_mean_7"] = float(np.dot(s_arr, w_exp) / np.sum(w_exp))
    else:
        row["ewm_mean_7"] = 0.0

    promo_flag = int(levers.get("promo_flag", 0))
    row["promo_flag"] = promo_flag
    row["promo_streak"] = float(promo_streak + 1 if promo_flag else 0.0)
    row["holiday_flag"] = float(levers.get("holiday_flag", 0))
    row["marketing_spend"] = float(levers.get("marketing_spend", 0))
    row["price"] = float(levers.get("price", 0))
    row["staff_count"] = float(levers.get("staff_count", 0))
    row["source"] = int(source_code)

    return np.array([row[col] for col in FEATURE_COLS], dtype=float)


def forecast(store_id="syn_001", horizon_days=30, start_date=None, sigma=None, confidence=0.95):
    """
    Inference API: Load the saved XGBoost model and generate point
    predictions and confidence bounds for `horizon_days`.

    The store's real history (from features.csv) is used as seed state when
    available; otherwise a deterministic synthetic history is generated so any
    store id can be forecast. Feature rows are rebuilt recursively day-by-day,
    feeding each prediction back in as the newest observation.
    """
    model = _get_cached_model()

    z = _z_score(confidence)
    history_df, last_date, source_code = _load_store_history(store_id)

    levers = {
        col: float(history_df[col].iloc[-1])
        for col in ["promo_flag", "holiday_flag", "marketing_spend", "price", "staff_count"]
        if col in history_df.columns
    }
    promo_streak = 0.0
    if "promo_streak" in history_df.columns and not np.isnan(history_df["promo_streak"].iloc[-1]):
        promo_streak = float(history_df["promo_streak"].iloc[-1])

    recent_mean = float(history_df["sales"].iloc[-min(28, len(history_df)):].mean())
    band_fraction = _error_band_fraction(recent_mean)
    sales_hist = history_df["sales"].astype(float).tolist()

    if start_date is None:
        start = pd.Timestamp.now().floor("D") + pd.Timedelta(days=1)
    else:
        start = pd.to_datetime(start_date)

    results = []
    for i in range(horizon_days):
        forecast_date = start + pd.Timedelta(days=i)
        feature_row = _build_feature_row(
            forecast_date, sales_hist, levers, promo_streak, source_code
        )
        predicted = float(model.predict(feature_row.reshape(1, -1))[0])
        predicted = max(0.0, predicted)

        if sigma is None:
            sd = band_fraction * predicted
        else:
            sd = float(sigma)

        results.append({
            "date": forecast_date.strftime("%Y-%m-%d"),
            "store_id": store_id,
            "predicted_sales": round(predicted, 2),
            "lower_bound": round(max(0.0, predicted - z * sd), 2),
            "upper_bound": round(predicted + z * sd, 2),
        })

        sales_hist.append(predicted)
        promo_streak = promo_streak + 1 if levers.get("promo_flag", 0) else 0.0

    return results


def run_pipeline():
    print("=== AI Digital Twin Forecasting Pipeline (XGBoost Best Model) ===")
    features_csv = os.path.join(PROJECT_ROOT, "features.csv")
    final_csv = os.path.join(PROJECT_ROOT, "final_dataset.csv")

    if os.path.exists(features_csv):
        print(f"Loading pre-computed features from {features_csv}...")
        df = pd.read_csv(features_csv, low_memory=False, dtype={"store_id": str})
        df["date"] = pd.to_datetime(df["date"])
    elif os.path.exists(final_csv):
        print(f"Generating features from {final_csv}...")
        raw_df = pd.read_csv(final_csv)
        df = create_features(raw_df, drop_na=True)
    else:
        raise FileNotFoundError("Neither features.csv nor final_dataset.csv found.")

    # Option B data coherence: clip negative sales (e.g. UCI) and encode source
    df["sales"] = df["sales"].clip(lower=0.0)
    if "source" in df.columns:
        df["source"] = df["source"].map(SOURCE_ENCODING).fillna(SOURCE_ENCODING["synthetic"]).astype(int)
    else:
        df["source"] = SOURCE_ENCODING["synthetic"]

    print(f"Total dataset size: {len(df)} rows.")

    print("\nSplitting dataset chronologically (70% Train, 15% Val, 15% Test)...")
    train_df, val_df, test_df = split_chronological(df)
    print(f"Train size: {len(train_df)} | Val size: {len(val_df)} | Test size: {len(test_df)}")

    print("\n--- Training XGBoost (Best Forecasting Model) ---")
    xgb_model, xgb_metrics, _ = train_xgboost(train_df, val_df, test_df)
    print(f"XGBoost Test Metrics: {xgb_metrics}")

    print("\n--- Evaluating Naive Baselines ---")
    naive_metrics = evaluate_naive_baselines(test_df)
    for b_name, b_met in naive_metrics.items():
        print(f"Baseline [{b_name}]: {b_met}")

    # Compile Summary
    summary = {
        "Best_Model": "XGBoost",
        "XGBoost": xgb_metrics,
        "Baselines": naive_metrics,
        "Feature_Columns": FEATURE_COLS
    }

    summary_path = os.path.join(MODELS_DIR, "metrics_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\nSaved evaluation metrics summary to: {summary_path}")
    print("\n=== Forecasting Engine Training Complete ===")


if __name__ == "__main__":
    run_pipeline()

