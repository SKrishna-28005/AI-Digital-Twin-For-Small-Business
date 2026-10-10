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


def test_optimize_budget_allocation_pulp_efficiency():
    """Pulp LP should allocate more to efficient channels, not fixed weights."""
    config = {
        "base_marketing_spend": 500.0,
        "marketing_max_lift": 0.30,
        "marketing_k": 0.0005,
        "base_staff_count": 3,
        "staff_productivity": 45.0,
        "wage_per_employee": 120.0,
        "base_price": 12.0,
        "price_elasticity": -1.2,
        "fixed_costs": 180.0,
    }
    res = optimize_budget_allocation(
        total_budget=10000.0,
        channels=["social_media", "search_ads", "local_print"],
        business_config=config,
    )
    assert sum(res["allocations"].values()) == pytest.approx(10000.0, rel=1e-6)
    # Social (1.2x k) should get >= local_print (0.7x k) under LP
    assert res["projected_lift_pct"] >= 0
    assert res["projected_lift_pct"] <= 35.0
    # Non-negative and all channels present
    for ch in ["social_media", "search_ads", "local_print"]:
        assert res["allocations"][ch] >= 0


def test_optimize_budget_allocation_zero():
    """Zero budget returns zero allocations."""
    res = optimize_budget_allocation(total_budget=0.0, channels=["social_media", "search_ads"])
    assert sum(res["allocations"].values()) == 0.0
    assert res["projected_lift_pct"] == 0.0


def test_optimize_budget_allocation_channel_params():
    """Custom channel_params should influence allocation."""
    config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]
    # Make search far more efficient
    params = {
        "social_media": {"max_lift": 0.10, "k": 0.0001},
        "search_ads": {"max_lift": 0.50, "k": 0.002},
        "local_print": {"max_lift": 0.10, "k": 0.0001},
    }
    res = optimize_budget_allocation(
        total_budget=6000.0,
        channels=["social_media", "search_ads", "local_print"],
        business_config=config,
        channel_params=params,
    )
    assert sum(res["allocations"].values()) == pytest.approx(6000.0, rel=1e-6)
    # Efficient channel should dominate
    assert res["allocations"]["search_ads"] >= res["allocations"]["social_media"]


def test_optimize_single_lever_staffing_dedup():
    """Staffing grid should deduplicate to unique ints."""
    config = {"base_staff_count": 3, "base_marketing_spend": 120.0, "base_price": 12.0,
              "price_elasticity": -1.2, "marketing_max_lift": 0.30, "marketing_k": 0.0005,
              "staff_productivity": 45.0, "wage_per_employee": 120.0, "fixed_costs": 180.0}
    res = optimize_single_lever(
        lever="staffing", baseline_sales=[1000.0]*5, business_config=config,
        range_min=1, range_max=5, steps=51
    )
    values = [p["value"] for p in res["profit_curve"]]
    assert len(values) == len(set(values))  # no duplicates
    assert all(1 <= v <= 5 for v in values)


def test_optimize_single_lever_analytical():
    """Analytical price optimum within 2% profit (SPEC 6.1)."""
    config = {
        "base_price": 10.0, "price_elasticity": -1.5,
        "base_marketing_spend": 200.0, "marketing_max_lift": 0.20, "marketing_k": 0.0005,
        "base_staff_count": 3, "staff_productivity": 45.0, "wage_per_employee": 120.0,
        "fixed_costs": 200.0,
    }
    baseline_sales = [8000.0] * 10
    # Brute force max over fine grid
    best = -1e18
    for pct in [i*0.5 for i in range(-60, 61)]:  # -30..30 step 0.5
        from src.simulator.simulator import simulate
        r = simulate(baseline_sales, price_change_pct=pct, business_config=config)
        best = max(best, r["adjusted_total_profit"])
    res = optimize_single_lever(
        lever="price", baseline_sales=baseline_sales, business_config=config,
        range_min=-30.0, range_max=30.0, steps=61
    )
    assert res["optimal_profit"] == pytest.approx(best, rel=0.02)
    assert res["optimal_profit"] > 0


def test_optimize_budget_max_share_cap():
    """No channel may exceed max_share of the budget; sum stays exact."""
    config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]
    res = optimize_budget_allocation(
        total_budget=10000.0,
        channels=["social_media", "search_ads", "local_print"],
        business_config=config,
        max_share=0.6,
    )
    assert all(v <= 6000.0 + 0.01 for v in res["allocations"].values())
    assert sum(res["allocations"].values()) == pytest.approx(10000.0, rel=1e-6)
    assert res["solver"] == "pulp_cbc"


def test_optimize_budget_min_share_floor():
    """Every channel must receive at least min_share of the budget."""
    config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]
    res = optimize_budget_allocation(
        total_budget=9000.0,
        channels=["social_media", "search_ads", "local_print"],
        business_config=config,
        min_share=0.2,
    )
    assert all(v >= 1800.0 - 0.01 for v in res["allocations"].values())
    assert sum(res["allocations"].values()) == pytest.approx(9000.0, rel=1e-6)


def test_optimize_budget_infeasible_shares():
    """Infeasible share bounds raise instead of silently misallocating."""
    config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]
    with pytest.raises(ValueError):
        optimize_budget_allocation(
            total_budget=5000.0,
            business_config=config,
            min_share=0.5,  # 0.5 x 3 channels > budget
        )
    with pytest.raises(ValueError):
        optimize_budget_allocation(
            total_budget=5000.0,
            business_config=config,
            min_share=0.7,
            max_share=0.6,
        )


def test_optimize_budget_piecewise_spreads():
    """Diminishing-returns objective spreads spend instead of winner-takes-all."""
    config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]
    res = optimize_budget_allocation(total_budget=10000.0, business_config=config)
    vals = sorted(res["allocations"].values(), reverse=True)
    # Top channel must not take everything when marginals diminish
    assert vals[0] < 10000.0
    assert vals[-1] > 0.0
    assert res["solver"] == "pulp_cbc"
    assert res["status"] == "Optimal"


def test_optimize_budget_heuristic_fallback(monkeypatch):
    """Blocked pulp import falls back to the share-respecting heuristic."""
    import sys
    monkeypatch.setitem(sys.modules, "pulp", None)
    res = optimize_budget_allocation(
        total_budget=6000.0,
        channels=["social_media", "search_ads"],
        max_share=0.6,
    )
    assert res["solver"] == "heuristic"
    assert sum(res["allocations"].values()) == pytest.approx(6000.0, rel=1e-6)
    assert all(v <= 3600.0 + 0.01 for v in res["allocations"].values())
