import os
import pytest
import pandas as pd
import numpy as np
from src.data.feature_engineering import create_features
from src.forecasting.forecasting_engine import (
    calculate_metrics, split_chronological, FEATURE_COLS
)
from src.forecasting.inference import forecast, _build_feature_row

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PATH = os.path.join(PROJECT_ROOT, "models", "xgb_model.joblib")
HAS_MODEL = os.path.exists(MODEL_PATH)


@pytest.fixture(scope="module")
def sample_df():
    """Reusable synthetic store history (one store, 60 days)."""
    dates = pd.date_range("2021-01-01", periods=60, freq="D")
    rng = np.random.default_rng(7)
    return pd.DataFrame({
        "date": dates,
        "store_id": ["store_1"] * 60,
        "source": ["test"] * 60,
        "sales": rng.uniform(100, 500, 60),
        "price": [10.0] * 60,
        "promo_flag": [0] * 60,
        "marketing_spend": [0.0] * 60,
        "staff_count": [5] * 60,
        "holiday_flag": [0] * 60,
        "region": ["North"] * 60
    })


def test_feature_engineering_columns(sample_df):
    """Verify feature engineering produces expected calendar, lag, and rolling columns."""
    df_feat = create_features(sample_df, drop_na=True)

    # Verify feature columns exist
    for col in FEATURE_COLS:
        assert col in df_feat.columns, f"Missing feature column: {col}"

    # Verify no NaN values in lag_28 after drop_na=True
    assert df_feat["lag_28"].isnull().sum() == 0


def test_feature_values_are_correct(sample_df):
    """Verify engineered feature VALUES are correct (per TEST_PLAN)."""
    df_feat = create_features(sample_df, drop_na=True).sort_values("date").reset_index(drop=True)
    sales = df_feat["sales"].values

    # lag_7[i] == sales[i-7]
    assert np.allclose(df_feat["lag_7"].values[7:], sales[:-7])

    # rolling_mean_7[i] == mean of the 7 days BEFORE i (excludes current day)
    rm7 = df_feat["rolling_mean_7"].values
    for i in range(7, len(sales)):
        assert rm7[i] == pytest.approx(sales[i - 7:i].mean())

    # sales_momentum == lag_1 - lag_7
    assert np.allclose(df_feat["sales_momentum"].values[7:],
                       df_feat["lag_1"].values[7:] - df_feat["lag_7"].values[7:])


def test_calculate_metrics():
    """Verify evaluation metric calculations match expected mathematical outputs."""
    y_true = [100.0, 200.0, 300.0, 400.0]
    y_pred = [110.0, 190.0, 310.0, 390.0]

    metrics = calculate_metrics(y_true, y_pred)

    assert "MAPE" in metrics
    assert "WMAPE" in metrics
    assert "RMSE" in metrics
    assert "MAE" in metrics
    assert "R2" in metrics

    assert metrics["MAE"] == 10.0
    assert metrics["R2"] > 0.95
    assert metrics["WMAPE"] > 0
    # Robust to a near-zero actual that would explode raw MAPE
    robust = calculate_metrics([100.0, 0.0, 300.0], [110.0, 5.0, 285.0])
    assert robust["WMAPE"] < 20.0


def test_split_chronological():
    """Verify chronological split guarantees non-overlapping splits."""
    dates = pd.date_range("2021-01-01", periods=100, freq="D")
    sample_df = pd.DataFrame({
        "date": dates,
        "sales": range(100)
    })

    train_df, val_df, test_df = split_chronological(sample_df, train_pct=0.7, val_pct=0.15)

    assert len(train_df) == 70
    assert len(val_df) == 15
    assert len(test_df) == 15

    assert train_df["date"].max() < val_df["date"].min()
    assert val_df["date"].max() < test_df["date"].min()


def test_split_chronological_keeps_dates_together():
    """A single calendar date must not straddle two splits (per-store split)."""
    dates = pd.date_range("2021-01-01", periods=10, freq="D")
    df = pd.DataFrame({
        "date": list(dates) * 2,
        "store_id": ["a"] * 10 + ["b"] * 10,
        "sales": list(range(10)) + list(range(10, 20)),
    })
    train_df, val_df, test_df = split_chronological(df, train_pct=0.6, val_pct=0.8)

    # every row is assigned to exactly one split
    assert len(train_df) + len(val_df) + len(test_df) == 20
    # no calendar date appears in more than one split
    assert set(train_df["date"]) & set(val_df["date"]) == set()
    assert set(val_df["date"]) & set(test_df["date"]) == set()
    assert set(train_df["date"]) & set(test_df["date"]) == set()
    assert len(set(train_df["date"]) | set(val_df["date"]) | set(test_df["date"])) == 10


@pytest.mark.skipif(not HAS_MODEL, reason="Trained model binary not present (run src/forecasting/forecasting_engine.py)")
def test_forecast_inference_api():
    """Verify forecast API returns a valid horizon with ordered, positive values."""
    results = forecast(store_id="syn_001", horizon_days=7)

    assert len(results) == 7
    for i, r in enumerate(results):
        assert isinstance(r["date"], str)
        assert r["store_id"] == "syn_001"
        assert r["predicted_sales"] > 0
        assert r["predicted_sales"] <= r["upper_bound"]
        assert r["lower_bound"] <= r["predicted_sales"]
        assert r["lower_bound"] >= 0
        # dates advance daily
        assert i == 0 or pd.Timestamp(r["date"]) == pd.Timestamp(results[i - 1]["date"]) + pd.Timedelta(days=1)


@pytest.mark.skipif(not HAS_MODEL, reason="Trained model binary not present (run src/forecasting/forecasting_engine.py)")
def test_forecast_fallback_for_unknown_store():
    """Stores not present in features.csv must still forecast via synthetic fallback."""
    results = forecast(store_id="demo_urban_cafe", horizon_days=14)
    assert len(results) == 14
    assert all(r["predicted_sales"] > 0 for r in results)
    assert all(r["lower_bound"] <= r["predicted_sales"] <= r["upper_bound"] for r in results)


def test_build_feature_row_shape():
    """Feature row builder returns exactly FEATURE_COLS values in order."""
    import pandas as pd
    row = _build_feature_row(
        pd.Timestamp("2021-06-15"), [100.0] * 30,
        {"promo_flag": 0.0, "holiday_flag": 0.0, "marketing_spend": 0.0,
         "price": 10.0, "staff_count": 5.0},
        0, 0,
    )
    assert row.shape == (len(FEATURE_COLS),)
    assert all(np.isfinite(row))
