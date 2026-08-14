import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from scipy.optimize import curve_fit

DEFAULT_ELASTICITY = -1.2
DEFAULT_MARKETING_K = 0.0005
DEFAULT_MAX_LIFT = 0.30


def calibrate_price_elasticity(
    df: pd.DataFrame,
    price_col: str = "price",
    volume_col: str = "sales",
    default_elasticity: float = DEFAULT_ELASTICITY
) -> float:
    """
    Dynamically estimate Price Elasticity (ε) using Log-Log Ridge Regression.
    Model: ln(Volume) = α + ε * ln(Price) + e

    Parameters:
        df: Historical pandas DataFrame containing price and volume/sales data.
        price_col: Column name for item/unit price.
        volume_col: Column name for volume/sales units.
        default_elasticity: Fallback elasticity if data is insufficient.

    Returns:
        Calibrated price elasticity float bounded in [-3.5, -0.1].
    """
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return default_elasticity

    if price_col not in df.columns or volume_col not in df.columns:
        return default_elasticity

    # Filter strictly positive values
    valid_mask = (df[price_col] > 0) & (df[volume_col] > 0)
    valid_df = df[valid_mask]

    # Need at least 15 valid points with price variation
    if len(valid_df) < 15 or valid_df[price_col].nunique() <= 1:
        return default_elasticity

    try:
        log_price = np.log(valid_df[price_col].values).reshape(-1, 1)
        log_volume = np.log(valid_df[volume_col].values)

        # Fit LinearRegression to estimate unbiased log-log elasticity coefficient
        from sklearn.linear_model import LinearRegression
        model = LinearRegression()
        model.fit(log_price, log_volume)


        raw_elasticity = float(model.coef_[0])

        # Enforce economically defensible bounds: price elasticity for normal goods is negative
        # Range: -3.5 (highly elastic luxury) to -0.1 (inelastic essential)
        calibrated = max(min(raw_elasticity, -0.1), -3.5)
        return round(calibrated, 2)
    except Exception:
        return default_elasticity


def calibrate_marketing_k(
    spend_history: list[float] | np.ndarray,
    lift_history: list[float] | np.ndarray,
    default_k: float = DEFAULT_MARKETING_K,
    default_max_lift: float = DEFAULT_MAX_LIFT
) -> tuple[float, float]:
    """
    Dynamically estimate Marketing Saturation (k) and Max Lift (L_max) using Non-Linear Curve Fitting.
    Response curve: Lift(S) = L_max * (1 - exp(-k * S))

    Parameters:
        spend_history: List or array of historical marketing spend values.
        lift_history: List or array of corresponding relative sales lift ratios (e.g. 0.10 for +10% lift).
        default_k: Fallback k parameter.
        default_max_lift: Fallback max_lift parameter.

    Returns:
        Tuple of (calibrated_max_lift, calibrated_k).
    """
    if spend_history is None or lift_history is None:
        return default_max_lift, default_k

    spends = np.array(spend_history, dtype=float)
    lifts = np.array(lift_history, dtype=float)

    if len(spends) < 5 or len(spends) != len(lifts):
        return default_max_lift, default_k

    # Filter out non-finite or negative values
    valid_mask = np.isfinite(spends) & np.isfinite(lifts) & (spends >= 0)
    spends = spends[valid_mask]
    lifts = lifts[valid_mask]

    if len(spends) < 5 or np.max(spends) == 0:
        return default_max_lift, default_k

    def saturating_response(spend, max_lift, k):
        return max_lift * (1.0 - np.exp(-k * spend))

    try:
        popt, _ = curve_fit(
            saturating_response,
            spends,
            lifts,
            p0=[default_max_lift, default_k],
            bounds=([0.05, 1e-6], [0.80, 1e-2]),
            maxfev=2000
        )
        calibrated_max_lift = round(float(popt[0]), 3)
        calibrated_k = round(float(popt[1]), 6)
        return calibrated_max_lift, calibrated_k
    except Exception:
        return default_max_lift, default_k


def calibrate_business_config(
    data_df: pd.DataFrame | None = None,
    spend_history: list[float] | None = None,
    lift_history: list[float] | None = None,
    business_config: dict | None = None
) -> dict:
    """
    Returns an updated business configuration dictionary with dynamically calibrated parameters.
    """
    if business_config is None:
        config = {}
    else:
        config = business_config.copy()

    base_elasticity = config.get("price_elasticity", DEFAULT_ELASTICITY)
    base_k = config.get("marketing_k", DEFAULT_MARKETING_K)
    base_max_lift = config.get("marketing_max_lift", DEFAULT_MAX_LIFT)

    if data_df is not None:
        cal_elasticity = calibrate_price_elasticity(data_df, default_elasticity=base_elasticity)
        config["price_elasticity"] = cal_elasticity

    if spend_history is not None and lift_history is not None:
        cal_max_lift, cal_k = calibrate_marketing_k(
            spend_history=spend_history,
            lift_history=lift_history,
            default_k=base_k,
            default_max_lift=base_max_lift
        )
        config["marketing_max_lift"] = cal_max_lift
        config["marketing_k"] = cal_k

    return config
