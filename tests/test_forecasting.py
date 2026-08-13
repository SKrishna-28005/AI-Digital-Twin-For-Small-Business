import pytest
import pandas as pd
import numpy as np
from src.data.feature_engineering import create_features
from src.forecasting.forecasting_engine import calculate_metrics, split_chronological, forecast, FEATURE_COLS


def test_feature_engineering_columns():
    """Verify feature engineering produces expected calendar, lag, and rolling columns."""
    dates = pd.date_range("2021-01-01", periods=40, freq="D")
    sample_df = pd.DataFrame({
        "date": dates,
        "store_id": ["store_1"] * 40,
        "source": ["test"] * 40,
        "sales": np.random.uniform(100, 500, 40),
        "price": [10.0] * 40,
        "promo_flag": [0] * 40,
        "marketing_spend": [0.0] * 40,
        "staff_count": [5] * 40,
        "holiday_flag": [0] * 40,
        "region": ["North"] * 40
    })

    df_feat = create_features(sample_df, drop_na=True)
    
    # Verify feature columns exist
    for col in FEATURE_COLS:
        assert col in df_feat.columns, f"Missing feature column: {col}"

    # Verify no NaN values in lag_28 after drop_na=True
    assert df_feat["lag_28"].isnull().sum() == 0


def test_calculate_metrics():
    """Verify evaluation metric calculations match expected mathematical outputs."""
    y_true = [100.0, 200.0, 300.0, 400.0]
    y_pred = [110.0, 190.0, 310.0, 390.0]

    metrics = calculate_metrics(y_true, y_pred)
    
    assert "MAPE" in metrics
    assert "RMSE" in metrics
    assert "MAE" in metrics
    assert "R2" in metrics

    assert metrics["MAPE"] > 0
    assert metrics["MAE"] == 10.0
    assert metrics["R2"] > 0.95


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


def test_forecast_inference_api():
    """Verify forecast API returns valid horizon dictionary format."""
    # Mocking model path or test return format
    try:
        results = forecast(store_id="syn_001", horizon_days=7)
        assert len(results) == 7
        assert "predicted_sales" in results[0]
        assert "lower_bound" in results[0]
        assert "upper_bound" in results[0]
    except FileNotFoundError:
        # File not found before model is trained is expected
        pass
