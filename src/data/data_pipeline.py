

import os
import pandas as pd
import numpy as np

UNIFIED_COLUMNS = [
    "date", "store_id", "sales", "price", "promo_flag",
    "marketing_spend", "staff_count", "holiday_flag", "region", "source",
]

# Path pointing to workspace root
PACKAGE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(PACKAGE_DIR, "..", ".."))


# Exchange rate constants for currency standardization to USD ($)
EUR_TO_USD = 1.18  # Historical average for Rossmann (2013-2015 EUR/USD)
GBP_TO_USD = 1.55  # Historical average for UCI Retail (2009-2011 GBP/USD)


def _conform(df):
    """Ensure DataFrame has exactly UNIFIED_COLUMNS."""
    for col in UNIFIED_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    return df[UNIFIED_COLUMNS].copy()


def load_rossmann():
    """Load Rossmann store-sales, convert EUR to USD, and map to unified schema."""
    train_path = os.path.join(PROJECT_ROOT, "rossmann-store-sales", "train.csv")
    store_path = os.path.join(PROJECT_ROOT, "rossmann-store-sales", "store.csv")
    df = pd.read_csv(train_path, parse_dates=["Date"], low_memory=False)
    store_df = pd.read_csv(store_path, low_memory=False)
    df = df.merge(store_df, how="left", on="Store")
    out = pd.DataFrame({
        "date":            df["Date"],
        "store_id":        df["Store"].astype(str),
        "sales":           (df["Sales"] * EUR_TO_USD).round(2),
        "price":           np.nan,
        "promo_flag":      df["Promo"],
        "marketing_spend": np.nan,
        "staff_count":     np.nan,
        "holiday_flag":    df["StateHoliday"].apply(lambda x: 0 if str(x) == "0" else 1),
        "region":          df["StoreType"],
        "source":          "rossmann",
    })
    print("[Rossmann] %d rows loaded (normalized to USD)." % len(out))
    return _conform(out)


def load_walmart():
    """Load Walmart weekly-sales, enrich with features.csv, expand to daily."""
    wm_path   = os.path.join(PROJECT_ROOT, "walmart_cleaned.csv", "walmart_cleaned.csv")
    feat_path = os.path.join(PROJECT_ROOT, "features.csv")
    df = pd.read_csv(wm_path, parse_dates=["Date"], low_memory=False)
    df.rename(columns={
        "Store": "store", "Date": "date", "IsHoliday": "is_holiday",
        "Dept": "dept", "Weekly_Sales": "weekly_sales", "Type": "region",
    }, inplace=True)
    df_agg = (
        df.groupby(["store", "date", "is_holiday", "region"], as_index=False)
        .agg({"weekly_sales": "sum"})
    )
    if os.path.isfile(feat_path):
        feat = pd.read_csv(feat_path, parse_dates=["Date"], low_memory=False)
        feat.rename(columns={"Store": "store", "Date": "date"}, inplace=True)
        md_cols = ["MarkDown1", "MarkDown2", "MarkDown3", "MarkDown4", "MarkDown5"]
        feat["marketing_spend"] = feat[md_cols].mean(axis=1)
        df_agg = df_agg.merge(
            feat[["store", "date", "marketing_spend"]], on=["store", "date"], how="left"
        )
    else:
        df_agg["marketing_spend"] = np.nan
    records = []
    for _, row in df_agg.iterrows():
        week_start = row["date"]
        ms_daily = row["marketing_spend"] / 7.0 if pd.notna(row["marketing_spend"]) else np.nan
        for day_offset in range(7):
            records.append({
                "date":            week_start + pd.Timedelta(days=day_offset),
                "store_id":        str(int(row["store"])),
                "sales":           row["weekly_sales"] / 7.0,
                "price":           np.nan,
                "promo_flag":      np.nan,
                "marketing_spend": ms_daily,
                "staff_count":     np.nan,
                "holiday_flag":    int(row["is_holiday"]),
                "region":          row["region"],
                "source":          "walmart",
            })
    out = pd.DataFrame(records)
    print("[Walmart]  %d rows loaded." % len(out))
    return _conform(out)


def load_uci():
    """Load UCI Online Retail II (chunked) and aggregate to daily per country."""
    uci_path = os.path.join(PROJECT_ROOT, "online_retail_II.csv", "online_retail_II.csv")
    chunks = []
    for chunk in pd.read_csv(
        uci_path, parse_dates=["InvoiceDate"],
        dtype={"Customer ID": str}, chunksize=200000, low_memory=False,
    ):
        chunk = chunk[chunk["Quantity"] > 0].copy()
        chunk["sales"]    = chunk["Quantity"] * chunk["Price"]
        chunk["date"]     = chunk["InvoiceDate"].dt.normalize()
        chunk["store_id"] = "uci_" + chunk["Country"].fillna("Unknown")
        agg = (
            chunk.groupby(["date", "store_id", "Country"], as_index=False)
            .agg({"sales": "sum", "Price": "mean"})
        )
        chunks.append(agg)
    df_daily = pd.concat(chunks, ignore_index=True)
    df_daily = (
        df_daily.groupby(["date", "store_id", "Country"], as_index=False)
        .agg({"sales": "sum", "Price": "mean"})
    )
    out = pd.DataFrame({
        "date":            df_daily["date"],
        "store_id":        df_daily["store_id"],
        "sales":           (df_daily["sales"] * GBP_TO_USD).round(2),
        "price":           (df_daily["Price"] * GBP_TO_USD).round(2),
        "promo_flag":      np.nan,
        "marketing_spend": np.nan,
        "staff_count":     np.nan,
        "holiday_flag":    np.nan,
        "region":          df_daily["Country"],
        "source":          "uci",
    })
    print("[UCI]      %d rows loaded (normalized to USD)." % len(out))
    return _conform(out)


def generate_synthetic(num_days=365, num_stores=50, start_date="2020-01-01", seed=42):
    """Generate reproducible synthetic dataset with per-store variability."""
    rng = np.random.default_rng(seed)
    start = pd.to_datetime(start_date)
    dates = pd.date_range(start, periods=num_days, freq="D")
    regions = ["North", "South", "East", "West"]
    store_ids  = ["syn_%03d" % i for i in range(1, num_stores + 1)]
    store_regs = {s: rng.choice(regions) for s in store_ids}
    rows = []
    for store in store_ids:
        base_sales = rng.gamma(shape=2.0, scale=1000.0)
        for date in dates:
            promo = int(rng.binomial(1, 0.2))
            sales = base_sales * rng.gamma(1.0, 1.0) * (1.15 if promo else 1.0)
            rows.append({
                "date":            date,
                "store_id":        store,
                "sales":           round(float(sales), 2),
                "price":           round(float(rng.uniform(5, 100)), 2),
                "promo_flag":      promo,
                "marketing_spend": round(float(rng.normal(5000, 1500)), 2),
                "staff_count":     int(rng.poisson(20)),
                "holiday_flag":    int(rng.binomial(1, 0.05)),
                "region":          store_regs[store],
                "source":          "synthetic",
            })
    out = pd.DataFrame(rows)
    print("[Synthetic] %d rows generated." % len(out))
    return _conform(out)


def main():
    print("=== AI Twin Data Pipeline ===")
    dfs = []

    rossmann_dir = os.path.join(PROJECT_ROOT, "rossmann-store-sales")
    if os.path.isdir(rossmann_dir):
        try:
            dfs.append(load_rossmann())
        except Exception as e:
            print("[WARN] Rossmann failed: %s" % e)
    else:
        print("[SKIP] Rossmann data not found.")

    walmart_path = os.path.join(PROJECT_ROOT, "walmart_cleaned.csv", "walmart_cleaned.csv")
    if os.path.isfile(walmart_path):
        try:
            dfs.append(load_walmart())
        except Exception as e:
            print("[WARN] Walmart failed: %s" % e)
    else:
        print("[SKIP] Walmart data not found.")

    uci_path = os.path.join(PROJECT_ROOT, "online_retail_II.csv", "online_retail_II.csv")
    if os.path.isfile(uci_path):
        try:
            dfs.append(load_uci())
        except Exception as e:
            print("[WARN] UCI failed: %s" % e)
    else:
        print("[SKIP] UCI data not found.")

    dfs.append(generate_synthetic(num_days=365, num_stores=50, seed=42))

    print("\nMerging all datasets...")
    final_df = pd.concat(dfs, ignore_index=True)
    final_df["date"] = pd.to_datetime(final_df["date"])
    final_df.sort_values(["source", "store_id", "date"], inplace=True)
    final_df.reset_index(drop=True, inplace=True)

    print("\n=== Final Dataset Summary ===")
    print("Total rows : %d" % len(final_df))
    print("Date range : %s to %s" % (final_df["date"].min().date(), final_df["date"].max().date()))
    print("\nRows per source:")
    print(final_df["source"].value_counts().to_string())
    print("\nNull counts:")
    print(final_df.isnull().sum().to_string())

    output_path = os.path.join(PROJECT_ROOT, "final_dataset.csv")
    final_df.to_csv(output_path, index=False)
    print("\nFinal dataset written to: %s" % output_path)


if __name__ == "__main__":
    main()
