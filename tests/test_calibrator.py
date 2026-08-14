import pytest
import numpy as np
import pandas as pd
from src.simulator.calibrator import (
    calibrate_price_elasticity,
    calibrate_marketing_k,
    calibrate_business_config
)
from src.simulator.simulator import simulate, DEFAULT_DEMO_BUSINESSES


def test_calibrate_price_elasticity_recovery():
    """Verify log-log regression recovers known synthetic price elasticity."""
    np.random.seed(42)
    true_elasticity = -1.5
    prices = np.random.uniform(8.0, 15.0, size=50)
    # log(volume) = log(1000) + elasticity * log(price/10) + noise
    log_v = np.log(1000) + true_elasticity * (np.log(prices) - np.log(10.0)) + np.random.normal(0, 0.02, size=50)
    volumes = np.exp(log_v)

    df = pd.DataFrame({"price": prices, "sales": volumes})

    est_elasticity = calibrate_price_elasticity(df, price_col="price", volume_col="sales")

    assert pytest.approx(est_elasticity, abs=0.15) == true_elasticity
    assert est_elasticity < 0.0  # Must be negative for price elasticity


def test_calibrate_price_elasticity_fallback():
    """Verify fallback defaults when dataset is missing or invalid."""
    default_val = -1.2

    # None input
    assert calibrate_price_elasticity(None) == default_val

    # Empty DataFrame
    assert calibrate_price_elasticity(pd.DataFrame()) == default_val

    # Insufficient rows (< 15)
    short_df = pd.DataFrame({"price": [10.0] * 5, "sales": [100.0] * 5})
    assert calibrate_price_elasticity(short_df) == default_val

    # No price variation
    const_df = pd.DataFrame({"price": [10.0] * 20, "sales": np.random.uniform(90, 110, 20)})
    assert calibrate_price_elasticity(const_df) == default_val


def test_calibrate_marketing_k_recovery():
    """Verify non-linear curve fitting recovers synthetic marketing saturation parameters."""
    np.random.seed(42)
    true_max_lift = 0.35
    true_k = 0.0005

    spends = np.linspace(100, 5000, 20)
    lifts = true_max_lift * (1.0 - np.exp(-true_k * spends)) + np.random.normal(0, 0.005, size=20)

    est_max_lift, est_k = calibrate_marketing_k(spends, lifts)

    assert pytest.approx(est_max_lift, abs=0.05) == true_max_lift
    assert pytest.approx(est_k, rel=0.25) == true_k


def test_calibrate_marketing_k_fallback():
    """Verify fallback behavior for marketing calibration when data is sparse or invalid."""
    def_lift, def_k = 0.30, 0.0005

    # Short history (< 5)
    m_lift, m_k = calibrate_marketing_k([100, 200], [0.05, 0.08])
    assert (m_lift, m_k) == (def_lift, def_k)

    # Mismatched lengths
    m_lift, m_k = calibrate_marketing_k([100, 200, 300, 400, 500], [0.05, 0.08])
    assert (m_lift, m_k) == (def_lift, def_k)


def test_simulate_with_dynamic_calibration():
    """Verify simulator operates cleanly when passing historical data for dynamic calibration."""
    np.random.seed(42)
    prices = np.random.uniform(10.0, 14.0, size=30)
    sales = 500 * ((prices / 12.0) ** (-1.8)) + np.random.normal(0, 5, size=30)
    df = pd.DataFrame({"price": prices, "sales": sales})

    spends = np.linspace(200, 4000, 10)
    lifts = 0.30 * (1.0 - np.exp(-0.0004 * spends))

    res = simulate(
        baseline_sales=[1000.0, 1100.0],
        price_change_pct=5.0,
        historical_df=df,
        spend_history=spends,
        lift_history=lifts
    )

    assert "adjusted_sales" in res
    assert "kpi_deltas" in res
    assert len(res["adjusted_sales"]) == 2
