import os
import pandas as pd
import numpy as np

PACKAGE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(PACKAGE_DIR, "..", ".."))

INPUT_CSV = os.path.join(PROJECT_ROOT, "final_dataset.csv")
OUTPUT_CSV = os.path.join(PROJECT_ROOT, "features.csv")


def generate_time_features(df):
    """Generate calendar time features from date column."""
    dt = df["date"].dt
    df["day_of_week"] = dt.dayofweek
    df["day_of_month"] = dt.day
    df["month"] = dt.month
    df["week_of_year"] = dt.isocalendar().week.astype(int)
    df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
    df["is_month_start"] = dt.is_month_start.astype(int)
    df["is_month_end"] = dt.is_month_end.astype(int)
    df["quarter"] = dt.quarter
    return df


def generate_lag_and_rolling_features(df):
    """Generate lag, momentum, and rolling window features per store."""
    df = df.sort_values(["source", "store_id", "date"]).reset_index(drop=True)
    grouped = df.groupby(["source", "store_id"])["sales"]

    # Lags
    for lag in [1, 7, 14, 28]:
        df[f"lag_{lag}"] = grouped.shift(lag)

    # Rolling statistics
    for w in [7, 14, 28]:
        df[f"rolling_mean_{w}"] = grouped.shift(1).transform(lambda x: x.rolling(w, min_periods=1).mean())
    
    for w in [7, 28]:
        df[f"rolling_std_{w}"] = grouped.shift(1).transform(lambda x: x.rolling(w, min_periods=1).std()).fillna(0)

    # Exponentially weighted mean
    df["ewm_mean_7"] = grouped.shift(1).transform(lambda x: x.ewm(span=7, min_periods=1).mean())

    # Derived momentum
    df["sales_momentum"] = df["lag_1"] - df["lag_7"]

    # Vectorized Promo streak
    if "promo_flag" in df.columns:
        p = df["promo_flag"].fillna(0).astype(int)
        is_zero = (p == 0)
        group_id = is_zero.cumsum()
        df["promo_streak"] = p.groupby(group_id).cumsum()
    else:
        df["promo_streak"] = 0

    return df


def create_features(df, drop_na=True):
    """Full feature engineering pipeline."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    
    # Fill missing binary/flag indicators
    df["promo_flag"] = df["promo_flag"].fillna(0).astype(int)
    df["holiday_flag"] = df["holiday_flag"].fillna(0).astype(int)
    df["marketing_spend"] = df["marketing_spend"].fillna(0.0)
    df["price"] = df["price"].fillna(df.groupby("store_id")["price"].transform("median")).fillna(0.0)
    df["staff_count"] = df["staff_count"].fillna(df.groupby("store_id")["staff_count"].transform("median")).fillna(0.0)

    df = generate_time_features(df)
    df = generate_lag_and_rolling_features(df)

    if drop_na:
        # Drop rows where major lag (lag_28) is NaN due to sequence start
        df = df.dropna(subset=["lag_28"]).reset_index(drop=True)

    return df


def main():
    print("=== Feature Engineering Pipeline ===")
    if not os.path.exists(INPUT_CSV):
        raise FileNotFoundError(f"Input dataset not found at {INPUT_CSV}. Run data_pipeline.py first.")

    print(f"Loading {INPUT_CSV}...")
    df = pd.read_csv(INPUT_CSV, low_memory=False, dtype={"store_id": str})
    print(f"Loaded dataset: {len(df)} rows.")

    print("Generating time, lag, rolling, and promotional features...")
    df_feat = create_features(df, drop_na=True)

    print(f"Features created successfully! Processed dataset shape: {df_feat.shape}")
    print("\nFeature Columns:")
    print(list(df_feat.columns))

    df_feat.to_csv(OUTPUT_CSV, index=False)
    print(f"\nSaved feature matrix to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
