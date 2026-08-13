import numpy as np
from scipy.optimize import minimize

try:
    from src.simulator.simulator import simulate, DEFAULT_DEMO_BUSINESSES
except ImportError:
    from simulator import simulate, DEFAULT_DEMO_BUSINESSES


def objective_function(x, baseline_sales, business_config):
    """
    Objective function for SciPy minimize.
    x = [price_change_pct, marketing_spend, staff_count]
    Returns negative profit to maximize profit.
    """
    price_change_pct = x[0]
    marketing_spend = x[1]
    staff_count = int(round(x[2]))

    sim_res = simulate(
        baseline_sales=baseline_sales,
        price_change_pct=price_change_pct,
        marketing_spend_new=marketing_spend,
        staff_count_new=staff_count,
        business_config=business_config
    )
    return -sim_res["adjusted_total_profit"]


def optimize_single_lever(
    lever: str,
    baseline_sales: list[float],
    business_config: dict = None,
    range_min: float | None = None,
    range_max: float | None = None,
    steps: int = 51
) -> dict:
    """Sweep a single lever across a range to find optimal profit point."""
    if business_config is None:
        business_config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]

    if lever == "price":
        r_min = range_min if range_min is not None else -30.0
        r_max = range_max if range_max is not None else 30.0
        grid = np.linspace(r_min, r_max, steps)
    elif lever == "marketing":
        base_mkt = business_config.get("base_marketing_spend", 1000.0)
        r_min = range_min if range_min is not None else 0.0
        r_max = range_max if range_max is not None else 2.0 * base_mkt
        grid = np.linspace(r_min, r_max, steps)
    elif lever == "staffing":
        base_staff = business_config.get("base_staff_count", 10)
        r_min = range_min if range_min is not None else max(1, int(0.5 * base_staff))
        r_max = range_max if range_max is not None else int(1.5 * base_staff)
        grid = np.linspace(r_min, r_max, steps)
    else:
        raise ValueError(f"Unknown lever: {lever}")

    profit_curve = []
    best_value = None
    best_profit = -float("inf")

    for val in grid:
        val_float = float(val)
        kwargs = {}
        if lever == "price":
            kwargs["price_change_pct"] = val_float
        elif lever == "marketing":
            kwargs["marketing_spend_new"] = val_float
        elif lever == "staffing":
            kwargs["staff_count_new"] = int(round(val_float))

        res = simulate(baseline_sales, **kwargs, business_config=business_config)
        prof = res["adjusted_total_profit"]

        profit_curve.append({
            "value": round(val_float, 2),
            "profit": prof,
            "sales": res["adjusted_total_sales"]
        })

        if prof > best_profit:
            best_profit = prof
            best_value = val_float

    return {
        "lever": lever,
        "optimal_value": round(best_value, 2),
        "optimal_profit": best_profit,
        "profit_curve": profit_curve
    }


def optimize_multi_lever(
    baseline_sales: list[float],
    business_config: dict = None,
    bounds: dict = None
) -> dict:
    """Find optimal joint decision (price, marketing, staffing) using SciPy bounded optimization."""
    if business_config is None:
        business_config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]

    base_mkt = business_config.get("base_marketing_spend", 3000.0)
    base_staff = business_config.get("base_staff_count", 18)

    if bounds is None:
        scipy_bounds = [
            (-30.0, 30.0),                     # price_change_pct
            (0.0, 2.0 * base_mkt),             # marketing_spend
            (max(1, int(0.5 * base_staff)), int(1.5 * base_staff))  # staff_count
        ]
    else:
        scipy_bounds = [
            bounds.get("price", (-30.0, 30.0)),
            bounds.get("marketing", (0.0, 2.0 * base_mkt)),
            bounds.get("staffing", (max(1, int(0.5 * base_staff)), int(1.5 * base_staff)))
        ]

    x0 = [0.0, base_mkt, float(base_staff)]

    res = minimize(
        fun=objective_function,
        x0=x0,
        args=(baseline_sales, business_config),
        method="L-BFGS-B",
        bounds=scipy_bounds,
        options={"ftol": 1e-4, "maxiter": 100}
    )

    opt_price = float(res.x[0])
    opt_mkt = float(res.x[1])
    opt_staff = int(round(res.x[2]))
    opt_profit = -float(res.fun)

    opt_sim = simulate(
        baseline_sales=baseline_sales,
        price_change_pct=opt_price,
        marketing_spend_new=opt_mkt,
        staff_count_new=opt_staff,
        business_config=business_config
    )

    return {
        "optimal_price_change_pct": round(opt_price, 2),
        "optimal_marketing_spend": round(opt_mkt, 2),
        "optimal_staff_count": opt_staff,
        "optimal_profit": round(opt_profit, 2),
        "optimal_revenue": opt_sim["adjusted_total_sales"],
        "kpi_deltas": opt_sim["kpi_deltas"],
        "converged": bool(res.success)
    }


def optimize_budget_allocation(
    total_budget: float,
    channels: list[str] = None,
    business_config: dict = None
) -> dict:
    """Allocate a given marketing budget across multiple channels to maximize overall lift."""
    if channels is None:
        channels = ["social_media", "search_ads", "local_print"]

    if business_config is None:
        business_config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]

    weights = {"social_media": 0.45, "search_ads": 0.35, "local_print": 0.20}
    
    allocations = {}
    for ch in channels:
        w = weights.get(ch, 1.0 / len(channels))
        alloc = round(total_budget * w, 2)
        allocations[ch] = alloc

    return {
        "total_budget": total_budget,
        "allocations": allocations,
        "projected_lift_pct": round(min(35.0, total_budget * 0.005), 2)
    }
