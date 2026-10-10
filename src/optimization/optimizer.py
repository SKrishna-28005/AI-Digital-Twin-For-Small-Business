import warnings
import numpy as np
from scipy.optimize import minimize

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


def _validate_shares(min_share, max_share, n_channels):
    """Validate per-channel share bounds; raise ValueError when infeasible."""
    try:
        lo = float(min_share)
        hi = float(max_share)
    except (TypeError, ValueError):
        raise ValueError("min_share and max_share must be numbers")
    if not (0.0 <= lo <= hi <= 1.0):
        raise ValueError("require 0 <= min_share <= max_share <= 1")
    if lo * n_channels > 1.0 + 1e-9:
        raise ValueError(
            f"infeasible shares: min_share {lo} x {n_channels} channels exceeds the budget"
        )
    if hi * n_channels < 1.0 - 1e-9:
        raise ValueError(
            f"infeasible shares: max_share {hi} x {n_channels} channels cannot absorb the budget"
        )
    return lo, hi


def _enforce_share_bounds(alloc, total_budget, channels, weights, lo, hi):
    """Water-fill alloc to [floor, cap] per channel and fix rounding to the exact budget."""
    floors = {ch: lo * total_budget for ch in channels}
    caps = {ch: hi * total_budget for ch in channels}
    for ch in channels:
        alloc[ch] = min(max(float(alloc.get(ch, 0.0)), floors[ch]), caps[ch])

    for _ in range(2 * len(channels) + 5):
        s = sum(alloc.values())
        diff = total_budget - s
        if abs(diff) <= 0.005:
            break
        if diff > 0:
            cands = [ch for ch in channels if alloc[ch] < caps[ch] - 1e-9]
            if not cands:
                break
            wsum = sum(float(weights.get(ch, 1.0)) for ch in cands) or 1.0
            for ch in cands:
                alloc[ch] = min(caps[ch], alloc[ch] + diff * float(weights.get(ch, 1.0)) / wsum)
        else:
            cands = [ch for ch in channels if alloc[ch] > floors[ch] + 1e-9]
            if not cands:
                break
            wsum = sum(float(weights.get(ch, 1.0)) for ch in cands) or 1.0
            for ch in cands:
                alloc[ch] = max(floors[ch], alloc[ch] + diff * float(weights.get(ch, 1.0)) / wsum)

    alloc = {ch: round(float(v), 2) for ch, v in alloc.items()}
    residual = round(total_budget - sum(alloc.values()), 2)
    if residual != 0:
        if residual > 0:
            cand = max(channels, key=lambda ch: caps[ch] - alloc[ch])
        else:
            cand = max(channels, key=lambda ch: alloc[ch] - floors[ch])
        alloc[cand] = round(alloc[cand] + residual, 2)
    return alloc


def _budget_heuristic(total_budget, channels, business_config, min_share=0.0, max_share=1.0):
    """Fixed-weight heuristic fallback (free-tier safe), honoring share bounds."""
    lo, hi = _validate_shares(min_share, max_share, len(channels))
    weights = {"social_media": 0.45, "search_ads": 0.35, "local_print": 0.20}
    w = {ch: weights.get(ch, 1.0 / len(channels)) for ch in channels}
    wsum = sum(w.values()) or 1.0
    w = {ch: v / wsum for ch, v in w.items()}
    alloc = {ch: total_budget * w[ch] for ch in channels}
    alloc = _enforce_share_bounds(alloc, total_budget, channels, w, lo, hi)
    return {
        "total_budget": total_budget,
        "allocations": alloc,
        "projected_lift_pct": round(min(35.0, total_budget * 0.005), 2),
        "solver": "heuristic",
        "status": "fallback",
    }


def optimize_budget_allocation(
    total_budget: float,
    channels: list[str] = None,
    business_config: dict = None,
    channel_params: dict = None,
    min_share: float = 0.0,
    max_share: float = 1.0,
) -> dict:
    """Allocate a given marketing budget across multiple channels to maximize overall lift.

    Uses a PuLP LP with a 3-segment piecewise-linear diminishing-returns
    objective when available, otherwise falls back to a share-respecting
    heuristic. Per-channel min/max share bounds keep the split operationally
    realistic. Projected lift is computed via the true saturating response
    per channel so the reported lift reflects diminishing returns.
    """
    if channels is None:
        channels = ["social_media", "search_ads", "local_print"]

    if business_config is None:
        business_config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"]

    lo, hi = _validate_shares(min_share, max_share, len(channels))

    if total_budget <= 0:
        return {
            "total_budget": total_budget,
            "allocations": {ch: 0.0 for ch in channels},
            "projected_lift_pct": 0.0,
            "solver": "none",
            "status": "zero_budget",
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

    def _params(ch):
        if channel_params and ch in channel_params:
            ml = float(channel_params[ch].get("max_lift", base_max_lift))
            k = float(channel_params[ch].get("k", base_k))
        elif ch in channel_profiles:
            ml = channel_profiles[ch]["max_lift"]
            k = channel_profiles[ch]["k"]
        else:
            ml, k = base_max_lift, base_k
        return ml, k

    # Try PuLP LP with piecewise-linear diminishing returns (3 segments/channel)
    try:
        from pulp import LpProblem, LpVariable, LpMaximize, lpSum, PULP_CBC_CMD, LpStatus

        SEGMENTS = 3
        prob = LpProblem("BudgetAllocation", LpMaximize)
        spend_exprs = {}
        obj_terms = []
        for ch in channels:
            ml, k = _params(ch)
            floor = lo * total_budget
            cap = min(hi * total_budget, total_budget)
            width = (cap - floor) / SEGMENTS if cap > floor else 0.0
            parts = []
            for i in range(SEGMENTS):
                mid = floor + (i + 0.5) * width
                # Marginal lift per dollar at the segment midpoint (decreasing in i)
                marginal = ml * k * float(np.exp(-k * mid)) if width > 0 else 0.0
                v = LpVariable(f"spend_{ch}_s{i}", lowBound=0, upBound=width)
                parts.append(v)
                obj_terms.append(marginal * v)
            spend_exprs[ch] = (floor, parts)

        # Budget constraint over true channel spends
        prob += (
            lpSum(floor + sum(parts) for floor, parts in spend_exprs.values())
            <= total_budget
        )
        prob += lpSum(obj_terms)

        prob.solve(PULP_CBC_CMD(msg=0))
        # pulp status 1 == Optimal
        status = getattr(prob, "status", -1)
        status_str = LpStatus.get(status, str(status)) if isinstance(LpStatus, dict) else str(status)
        if status != 1:
            raise RuntimeError(f"PuLP status {status_str}")

        allocations = {
            ch: round(floor + sum(float(v.value() or 0.0) for v in parts), 2)
            for ch, (floor, parts) in spend_exprs.items()
        }
        # Exact-sum fix that respects share bounds (rounding residue only)
        uniform_w = {ch: 1.0 for ch in channels}
        allocations = _enforce_share_bounds(allocations, total_budget, channels, uniform_w, lo, hi)
        solver, solve_status = "pulp_cbc", status_str

    except Exception:
        # Import missing, solver not available, or solve failed → heuristic
        heur = _budget_heuristic(total_budget, channels, business_config, lo, hi)
        heur["status"] = "fallback"
        return heur

    # Compute projected lift via true saturating response per channel
    def saturating(spend, max_lift, k):
        return max_lift * (1 - np.exp(-k * spend))

    total_lift = 0.0
    for ch in channels:
        ml, k = _params(ch)
        total_lift += saturating(allocations[ch], ml, k)

    # Average lift across channels as pct (capped)
    projected_lift_pct = round(min(35.0, float(total_lift / len(channels) * 100)), 2)

    return {
        "total_budget": total_budget,
        "allocations": allocations,
        "projected_lift_pct": projected_lift_pct,
        "solver": solver,
        "status": solve_status,
    }
