import pytest
from src.simulator.simulator import (
    compute_price_effect,
    compute_marketing_effect,
    compute_staffing_effect,
    compute_costs,
    simulate,
    DEFAULT_DEMO_BUSINESSES
)


def test_price_effect_constant_elasticity():
    """Verify price lever obeys constant elasticity demand curve math."""
    base_price = 10.0
    price_new = 11.0  # +10%
    elasticity = -1.2

    vol_mult, price_ratio = compute_price_effect(price_new, base_price, elasticity)

    expected_vol_mult = (1.1) ** (-1.2)  # ~0.8918 (-10.82% volume)
    assert pytest.approx(vol_mult, rel=1e-3) == expected_vol_mult
    assert pytest.approx(price_ratio, rel=1e-3) == 1.1


def test_marketing_effect_saturating():
    """Verify marketing spend obeys saturating response curve with diminishing returns."""
    base_spend = 1000.0
    double_spend = 2000.0

    effect_base = compute_marketing_effect(base_spend, base_spend, max_lift=0.30, k=0.0005)
    effect_double = compute_marketing_effect(double_spend, base_spend, max_lift=0.30, k=0.0005)

    assert effect_base == 1.0
    assert effect_double > 1.0

    # Test zero marketing spend
    effect_zero = compute_marketing_effect(0.0, base_spend, max_lift=0.30, k=0.0005)
    assert effect_zero < 1.0


def test_staffing_effect_capacity_limits():
    """Verify staffing capacity caps demand when understaffed."""
    prod = 50.0
    demand_units = 100.0

    # Adequate staff: 2 staff * 50 = 100 capacity
    assert compute_staffing_effect(2, demand_units, prod) == 1.0

    # Understaffed: 1 staff * 50 = 50 capacity (50% served)
    assert compute_staffing_effect(1, demand_units, prod) == 0.5


def test_simulate_full_pipeline():
    """Verify full simulator run with urban cafe demo business."""
    config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]
    baseline_sales = [1000.0, 1200.0, 1100.0]

    res = simulate(
        baseline_sales=baseline_sales,
        price_change_pct=10.0,  # +10% price
        marketing_spend_new=3500.0,
        staff_count_new=20,
        business_config=config
    )

    assert "adjusted_sales" in res
    assert "adjusted_profit" in res
    assert "kpi_deltas" in res
    assert len(res["adjusted_sales"]) == 3
    assert res["kpi_deltas"]["volume_change_pct"] < 0  # +10% price reduces volume
    assert res["explanation"] != ""
