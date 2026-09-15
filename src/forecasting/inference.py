import hashlib
import os
import json
import joblib
import numpy as np
import pandas as pd
from scipy import stats

PACKAGE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(PACKAGE_DIR, "..", ".."))
MODELS_DIR = os.path.join(PROJECT_ROOT, "models")

from src.forecasting.forecasting_engine import FEATURE_COLS, SOURCE_ENCODING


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
    """Return (history_df, last_date, source_code) for a store with in-memory caching."""
    if store_id in _STORE_HISTORY_CACHE:
        return _STORE_HISTORY_CACHE[store_id]

    levers = ["promo_flag", "holiday_flag", "marketing_spend", "price", "staff_count"]
    cols = ["date", "sales", "source", "promo_streak"] + levers
    features_csv = os.path.join(PROJECT_ROOT, "features.csv")

    if os.path.exists(features_csv):
        try:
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
        except Exception:
            pass  # fall through to synthetic fallback

    # Fallback: deterministic synthetic history for any store (e.g. demo businesses)
    # Uses stable hash for seed so the same store_id always yields the same history.
    seed = int.from_bytes(hashlib.md5(str(store_id).encode()).digest()[:4], "big")
    rng = np.random.default_rng(seed)

    # Tailor base levels to demo businesses when applicable
    try:
        from src.simulator.simulator import DEFAULT_DEMO_BUSINESSES  # lazy to avoid cycle
        cfg = DEFAULT_DEMO_BUSINESSES.get(store_id)
    except Exception:
        cfg = None

    if cfg is not None:
        base_price = float(cfg.get("base_price", 12.0))
        base_mkt = float(cfg.get("base_marketing_spend", 150.0))
        base_staff = int(cfg.get("base_staff_count", 3))
    else:
        base_price = 12.0
        base_mkt = 150.0
        base_staff = 3

    end = pd.Timestamp.now().floor("D")
    dates = pd.date_range(end=end, periods=num_days, freq="D")

    # Sales with weekly seasonality + gamma noise, anchored near base_price * 80 units
    base_sales_level = base_price * 75  # ~900 for cafe
    seasonal = 50 * np.sin(2 * np.pi * np.arange(num_days) / 7.0)
    gamma_noise = rng.gamma(2.0, 150, size=num_days)
    sales = np.clip(base_sales_level + seasonal + gamma_noise + rng.normal(0, 30, num_days), 50, None)

    promo_flag = rng.choice([0, 1], size=num_days, p=[0.88, 0.12])
    holiday_flag = rng.choice([0, 1], size=num_days, p=[0.98, 0.02])
    marketing_spend = np.clip(rng.normal(base_mkt, max(15, base_mkt * 0.25), size=num_days), 0, None)
    price = np.clip(rng.normal(base_price, base_price * 0.08, size=num_days), 1, None)
    staff_count = np.clip(rng.poisson(max(1, base_staff), size=num_days), 1, None)

    # Compute promo_streak like feature_engineering.py
    p = pd.Series(promo_flag.astype(int))
    is_zero = (p == 0)
    group_id = is_zero.cumsum()
    promo_streak = p.groupby(group_id).cumsum().astype(float).values

    history = pd.DataFrame({
        "date": dates,
        "sales": sales,
        "source": "synthetic",
        "promo_streak": promo_streak,
        "promo_flag": promo_flag,
        "holiday_flag": holiday_flag,
        "marketing_spend": marketing_spend,
        "price": price,
        "staff_count": staff_count,
    })

    res = (
        history.reset_index(drop=True),
        history["date"].max(),
        int(SOURCE_ENCODING["synthetic"]),
    )
    _STORE_HISTORY_CACHE[store_id] = res
    return res


def _build_feature_row(date, sales_hist, levers, promo_streak, source_code):
    """Rebuild the model's feature vector for one forecast day."""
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
