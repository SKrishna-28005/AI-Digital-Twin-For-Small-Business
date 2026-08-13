import pytest
from src.optimization.optimizer import optimize_single_lever, optimize_multi_lever, optimize_budget_allocation
from src.simulator.simulator import DEFAULT_DEMO_BUSINESSES


def test_optimize_single_lever_price():
    """Verify single-lever price optimization produces optimal profit point and curve."""
    config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]
    baseline_sales = [1000.0, 1000.0, 1000.0]

    res = optimize_single_lever(
        lever="price",
        baseline_sales=baseline_sales,
        business_config=config,
        range_min=-20.0,
        range_max=20.0,
        steps=21
    )

    assert res["lever"] == "price"
    assert "optimal_value" in res
    assert "optimal_profit" in res
    assert len(res["profit_curve"]) == 21


def test_optimize_multi_lever():
    """Verify multi-lever optimization converges to optimal joint parameters."""
    config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]
    baseline_sales = [8000.0, 8500.0, 9000.0]

    res = optimize_multi_lever(
        baseline_sales=baseline_sales,
        business_config=config
    )

    assert "optimal_price_change_pct" in res
    assert "optimal_marketing_spend" in res
    assert "optimal_staff_count" in res
    assert res["optimal_profit"] > 0
    assert res["converged"] is True


def test_optimize_budget_allocation():
    """Verify budget allocation splits budget across channels."""
    res = optimize_budget_allocation(
        total_budget=5000.0,
        channels=["social_media", "search_ads", "local_print"]
    )

    assert res["total_budget"] == 5000.0
    assert sum(res["allocations"].values()) == 5000.0
    assert "social_media" in res["allocations"]
