import os
import pandas as pd
import numpy as np

# Project root folder
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# Columns for final dataset
COLUMNS = ["date", "store_id", "sales", "price", "promo_flag",
           "marketing_spend", "staff_count", "holiday_flag", "region", "source"]

def fix_columns(df):
    """Make sure all columns exist."""
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = np.nan
    return df[COLUMNS]

# ------------------ Load each dataset ------------------

def load_rossmann():
    train = os.path.join(PROJECT_ROOT, "rossmann-store-sales", "train.csv")
    store = os.path.join(PROJECT_ROOT, "rossmann-store-sales", "store.csv")
    df = pd.read_csv(train, parse_dates=["Date"], low_memory=False)
    store_df = pd.read_csv(store)
    df = df.merge(store_df, on="Store")
    df["Sales"] = (df["Sales"] * 1.18).round(2)  # EUR → USD
    df["source"] = "rossmann"
    df.rename(columns={"Date": "date", "Store": "store_id", "Promo": "promo_flag",
                       "StoreType": "region"}, inplace=True)
    df["holiday_flag"] = (df["StateHoliday"] != "0").astype(int)
    print("Rossmann:", len(df))
    return fix_columns(df)

def load_walmart():
    path = os.path.join(PROJECT_ROOT, "walmart.csv")
    df = pd.read_csv(path, parse_dates=["Date"], engine="python")
    df.rename(columns={"Store": "store_id", "Date": "date", "Weekly_Sales": "sales",
                       "IsHoliday": "holiday_flag", "Type": "region"}, inplace=True)
    df["source"] = "walmart"
    print("Walmart:", len(df))
    return fix_columns(df)

def load_uci():
    path = os.path.join(PROJECT_ROOT, "online_retail_II.csv")
    df = pd.read_csv(path, parse_dates=["InvoiceDate"])
    df = df[df["Quantity"] > 0].copy()
    df["sales"] = df["Quantity"] * df["Price"]
    df["date"] = df["InvoiceDate"].dt.normalize()
    df["store_id"] = "uci_" + df["Country"].fillna("Unknown")
    df["source"] = "uci"
    print("UCI:", len(df))
    return fix_columns(df)

def make_synthetic():
    rng = np.random.default_rng(42)
    dates = pd.date_range("2020-01-01", periods=365)
    rows = []
    for s in range(50):
        sid = f"syn_{s+1:03d}"
        for d in dates:
            rows.append({
                "date": d,
                "store_id": sid,
                "sales": round(float(rng.gamma(2, 1000)), 2),
                "price": round(float(rng.uniform(5, 100)), 2),
                "promo_flag": rng.integers(0, 2),
                "marketing_spend": round(float(rng.normal(5000, 1500)), 2),
                "staff_count": int(rng.poisson(20)),
                "holiday_flag": rng.integers(0, 2),
                "region": rng.choice(["North", "South", "East", "West"]),
                "source": "synthetic"
            })
    df = pd.DataFrame(rows)
    print("Synthetic:", len(df))
    return fix_columns(df)

# ------------------ Main ------------------

def main():
    datasets = []
    for loader in [load_rossmann, load_walmart, load_uci, make_synthetic]:
        try:
            datasets.append(loader())
        except Exception as e:
            print("Skip:", loader.__name__, "-", e)

    final = pd.concat(datasets, ignore_index=True).sort_values(["source", "store_id", "date"])
    print("\nSummary\nRows:", len(final))
    print("Sources:\n", final["source"].value_counts())
    final.to_csv(os.path.join(PROJECT_ROOT, "final_dataset.csv"), index=False)
    print("\nFinal dataset saved successfully!")

if __name__ == "__main__":
    main()
