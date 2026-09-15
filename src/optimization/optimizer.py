import warnings
import numpy as np
from scipy.optimize import minimize

# Silence PuLP 3.x deprecation warnings (LpVariable direct, PULP_CBC_CMD) — handled via fallback
warnings.filterwarnings("ignore", category=DeprecationWarning, module="pulp.*")
warnings.filterwarnings("ignore", category=DeprecationWarning, module="pulp.apis.*")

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


def _objective_continuous(x, baseline_sales, business_config, staff_count):
    """Continuous objective for price/marketing with fixed staffing (smooth)."""
    price_change_pct = x[0]
    marketing_spend = x[1]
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
        # Generate int grid then deduplicate (avoids duplicate profit points)
        raw = np.linspace(r_min, r_max, steps)
        grid = np.array(sorted(set(int(round(v)) for v in raw)), dtype=float)
        # Ensure at least the bounds are represented
        if len(grid) < 2:
            grid = np.array([float(r_min), float(r_max)])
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
    """Find optimal joint decision (price, marketing, staffing) using SciPy bounded optimization.

    Staffing is handled as mixed-integer: outer grid over staffing values,
    inner L-BFGS-B over continuous price/marketing. This avoids the staircase
    non-differentiability of rounding inside the gradient.
    """
    if business_config is None:
        business_config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]

    base_mkt = business_config.get("base_marketing_spend", 120.0)
    base_staff = business_config.get("base_staff_count", 3)

    if bounds is None:
        price_bounds = (-30.0, 30.0)
        mkt_bounds = (0.0, 2.0 * base_mkt)
        staff_bounds = (max(1, int(0.5 * base_staff)), int(1.5 * base_staff))
    else:
        price_bounds = bounds.get("price", (-30.0, 30.0))
        mkt_bounds = bounds.get("marketing", (0.0, 2.0 * base_mkt))
        staff_bounds = bounds.get("staffing", (max(1, int(0.5 * base_staff)), int(1.5 * base_staff)))

    staff_min, staff_max = int(staff_bounds[0]), int(staff_bounds[1])
    # Small staffing range (typically 1-5 values) -> enumerate
    staffing_candidates = list(range(staff_min, staff_max + 1))
    # Cap enumeration to avoid explosion (max 5 candidates)
    if len(staffing_candidates) > 5:
        # Sample 5 evenly
        idx = np.linspace(0, len(staffing_candidates) - 1, 5, dtype=int)
        staffing_candidates = [staffing_candidates[i] for i in idx]

    best_overall = None
    best_fun = float("inf")
    best_x = None

    for staff in staffing_candidates:
        x0 = [0.0, base_mkt]
        scipy_bounds = [price_bounds, mkt_bounds]

        res = minimize(
            fun=_objective_continuous,
            x0=x0,
            args=(baseline_sales, business_config, staff),
            method="L-BFGS-B",
            bounds=scipy_bounds,
            options={"ftol": 1e-8, "maxiter": 200}
        )
        if res.fun < best_fun:
            best_fun = float(res.fun)
            best_x = [float(res.x[0]), float(res.x[1]), float(staff)]
            best_overall = res

    # Fallback if no candidate (should not happen)
    if best_x is None:
        res = minimize(
            fun=objective_function,
            x0=[0.0, base_mkt, float(base_staff)],
            args=(baseline_sales, business_config),
            method="L-BFGS-B",
            bounds=[price_bounds, mkt_bounds, staff_bounds],
            options={"ftol": 1e-8, "maxiter": 200}
        )
        opt_price = float(res.x[0])
        opt_mkt = float(res.x[1])
        opt_staff = int(round(res.x[2]))
        opt_profit = -float(res.fun)
        converged = bool(res.success)
    else:
        opt_price, opt_mkt, opt_staff = best_x[0], best_x[1], int(round(best_x[2]))
        opt_profit = -best_fun
        converged = bool(best_overall.success) if best_overall is not None else False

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
        "converged": converged
    }


def _budget_heuristic(total_budget, channels, business_config):
    """Fixed-weight heuristic fallback (free-tier safe)."""
    weights = {"social_media": 0.45, "search_ads": 0.35, "local_print": 0.20}
    allocations = {}
    for ch in channels:
        w = weights.get(ch, 1.0 / len(channels))
        alloc = round(total_budget * w, 2)
        allocations[ch] = alloc
    # Normalize to exact budget (handle rounding + unknown channels)
    s = sum(allocations.values())
    if s != 0 and abs(s - total_budget) > 0.01:
        # Scale
        scale = total_budget / s if s else 0
        for ch in allocations:
            allocations[ch] = round(allocations[ch] * scale, 2)
        # Fix rounding remainder on first channel
        diff = round(total_budget - sum(allocations.values()), 2)
        if diff != 0:
            allocations[channels[0]] = round(allocations[channels[0]] + diff, 2)
    return {
        "total_budget": total_budget,
        "allocations": allocations,
        "projected_lift_pct": round(min(35.0, total_budget * 0.005), 2)
    }


def optimize_budget_allocation(
    total_budget: float,
    channels: list[str] = None,
    business_config: dict = None,
    channel_params: dict = None
) -> dict:
    """Allocate a given marketing budget across multiple channels to maximize overall lift.

    Uses PuLP LP when available (linearized efficiency), otherwise falls back to
    heuristic. Projected lift is computed via the true saturating response
    per channel so the reported lift reflects diminishing returns.
    """
    if channels is None:
        channels = ["social_media", "search_ads", "local_print"]

    if business_config is None:
        business_config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]

    if total_budget <= 0:
        return {
            "total_budget": total_budget,
            "allocations": {ch: 0.0 for ch in channels},
            "projected_lift_pct": 0.0
        }

    # Derive per-channel efficiency from business_config / channel_params
    base_max_lift = float(business_config.get("marketing_max_lift", 0.30))
    base_k = float(business_config.get("marketing_k", 0.0005))

    # Channel-specific profiles (relative efficiency). Unknown channels get uniform.
    channel_profiles = {
        "social_media": {"max_lift": base_max_lift * 1.05, "k": base_k * 1.2},
        "search_ads": {"max_lift": base_max_lift * 0.95, "k": base_k * 1.1},
        "local_print": {"max_lift": base_max_lift * 0.65, "k": base_k * 0.7},
    }

    def _efficiency(ch):
        if channel_params and ch in channel_params:
            ml = float(channel_params[ch].get("max_lift", base_max_lift))
            k = float(channel_params[ch].get("k", base_k))
            return ml * k
        if ch in channel_profiles:
            return channel_profiles[ch]["max_lift"] * channel_profiles[ch]["k"]
        return 1.0 / len(channels)  # uniform for unknown

    # Try PuLP LP
    try:
        from pulp import LpProblem, LpVariable, LpMaximize, lpSum, PULP_CBC_CMD

        prob = LpProblem("BudgetAllocation", LpMaximize)
        spend_vars = {ch: LpVariable(f"spend_{ch}", lowBound=0, upBound=total_budget) for ch in channels}
        prob += lpSum(spend_vars.values()) <= total_budget

        # Piecewise linear: split budget into 3 segments per channel with decreasing marginal efficiency
        # For LP simplicity, maximize weighted sum with efficiency as linear coefficient.
        # This at least respects business_config unlike fixed weights.
        efficiencies = {ch: _efficiency(ch) for ch in channels}
        prob += lpSum(efficiencies[ch] * spend_vars[ch] for ch in channels)

        prob.solve(PULP_CBC_CMD(msg=0))
        # pulp status 1 == Optimal
        status = getattr(prob, "status", -1)
        if status != 1:
            raise RuntimeError(f"PuLP status {status}")

        allocations = {ch: round(float(spend_vars[ch].value() or 0.0), 2) for ch in channels}
        # Ensure sum == budget (CBC may leave slack for uniform efficiencies)
        s = sum(allocations.values())
        if abs(s - total_budget) > 0.01:
            # If all efficiencies equal, LP may not fill budget; distribute remainder equally
            remaining = total_budget - s
            if remaining > 0:
                per = round(remaining / len(channels), 2)
                for ch in channels:
                    allocations[ch] = round(allocations[ch] + per, 2)
                diff = round(total_budget - sum(allocations.values()), 2)
                if diff != 0:
                    allocations[channels[0]] = round(allocations[channels[0]] + diff, 2)
            elif remaining < 0:
                scale = total_budget / s if s else 0
                for ch in allocations:
                    allocations[ch] = round(allocations[ch] * scale, 2)

    except Exception:
        # Import missing, solver not available, or solve failed → heuristic
        return _budget_heuristic(total_budget, channels, business_config)

    # Compute projected lift via true saturating response per channel
    def saturating(spend, max_lift, k):
        return max_lift * (1 - np.exp(-k * spend))

    total_lift = 0.0
    for ch in channels:
        alloc = allocations[ch]
        if channel_params and ch in channel_params:
            ml = float(channel_params[ch].get("max_lift", base_max_lift))
            k = float(channel_params[ch].get("k", base_k))
        elif ch in channel_profiles:
            ml = channel_profiles[ch]["max_lift"]
            k = channel_profiles[ch]["k"]
        else:
            ml, k = base_max_lift, base_k
        total_lift += saturating(alloc, ml, k)

    # Average lift across channels as pct (capped)
    projected_lift_pct = round(min(35.0, float(total_lift / len(channels) * 100)), 2)

    return {
        "total_budget": total_budget,
        "allocations": allocations,
        "projected_lift_pct": projected_lift_pct
    }
