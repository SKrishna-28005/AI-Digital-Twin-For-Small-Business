# Optimization Engine Specification

## 1. Overview

The optimization engine takes the simulator as a **callable black‑box function** and searches for the lever settings that maximize profit (or any chosen KPI). It supports three modes: single‑lever sweep, multi‑lever continuous optimization, and budget allocation.

## 2. Objective Function

```python
def objective(params: dict, baseline_forecast: list, business_config: dict) -> float:
    """
    Returns NEGATIVE profit (for minimization).
    
    params: { "price_change_pct": float, "marketing_spend": float, "staff_count": int }
    """
    result = simulate(baseline_forecast, **params, business_config=business_config)
    total_profit = sum(day["adjusted_profit"] for day in result["adjusted_forecast"])
    return -total_profit  # negate for scipy minimize
```

**Profit formula:**
```
profit = revenue − costs
revenue = adjusted_sales (from simulator)
costs = fixed_costs + (staff_count × wage_per_employee) + marketing_spend
```

## 3. Optimization Modes

### 3.1 Single‑Lever Sweep (Grid Search)

**Use case**: User asks *"What's the best price point?"*

```python
def optimize_single_lever(
    lever: str,            # "price", "marketing", or "staffing"
    range_min: float,
    range_max: float,
    steps: int = 50,
    baseline_forecast: list,
    business_config: dict,
) -> dict:
    """
    Sweep one lever across a range, holding others constant.
    Returns the optimal value and a profit curve for charting.
    """
    grid = np.linspace(range_min, range_max, steps)
    profits = []
    for value in grid:
        params = {lever_param_name: value}
        result = simulate(baseline_forecast, **params, business_config=business_config)
        profits.append(sum_profit(result))
    
    best_idx = np.argmax(profits)
    return {
        "optimal_value": grid[best_idx],
        "optimal_profit": profits[best_idx],
        "profit_curve": [{"value": v, "profit": p} for v, p in zip(grid, profits)],
    }
```

**Default sweep ranges:**

| Lever | Range | Steps |
|-------|-------|-------|
| Price change (%) | −30% to +30% | 61 |
| Marketing spend | 0 to 2× current | 50 |
| Staff count | 50% to 150% of current | 21 |

### 3.2 Multi‑Lever Continuous Optimization (SciPy)

**Use case**: User asks *"What combination of price, marketing, and staffing maximizes profit?"*

```python
from scipy.optimize import minimize

def optimize_multi_lever(
    baseline_forecast: list,
    business_config: dict,
    bounds: dict = None,
) -> dict:
    """
    Find the optimal combination of all levers.
    """
    if bounds is None:
        bounds = {
            "price_change_pct": (-30, 30),
            "marketing_spend": (0, 2 * config["base_marketing_spend"]),
            "staff_count": (
                int(0.5 * config["base_staff_count"]),
                int(1.5 * config["base_staff_count"])
            ),
        }
    
    x0 = [0.0, config["base_marketing_spend"], config["base_staff_count"]]
    scipy_bounds = [bounds["price_change_pct"], bounds["marketing_spend"], bounds["staff_count"]]
    
    result = minimize(
        fun=lambda x: objective(
            {"price_change_pct": x[0], "marketing_spend": x[1], "staff_count": int(x[2])},
            baseline_forecast, business_config
        ),
        x0=x0,
        method="L-BFGS-B",
        bounds=scipy_bounds,
        options={"maxiter": 200, "ftol": 1e-8},
    )
    
    return {
        "optimal_price_change_pct": result.x[0],
        "optimal_marketing_spend": result.x[1],
        "optimal_staff_count": int(result.x[2]),
        "optimal_profit": -result.fun,
        "converged": result.success,
        "iterations": result.nit,
    }
```

### 3.3 Budget Allocation (PuLP Linear Program with Diminishing Returns)

**Use case**: *"I have $10,000 for marketing. How should I split it across social media, email, and print?"*

Implemented in `src/optimization/optimizer.py::optimize_budget_allocation`
(signature: `total_budget, channels, business_config, channel_params, min_share=0.0, max_share=1.0`):

```python
from pulp import LpMaximize, LpProblem, LpVariable, lpSum, PULP_CBC_CMD

prob = LpProblem("BudgetAllocation", LpMaximize)

# Decision variables: 3 spend segments per channel (piecewise diminishing returns)
# spend_ch = floor_ch + seg_ch_0 + seg_ch_1 + seg_ch_2, each segment bounded
# Segment marginal = max_lift * k * exp(-k * midpoint)  (decreasing per segment)

# Constraints: total spend <= budget; min_share * budget <= spend_ch <= max_share * budget
prob += lpSum(channel_spends) <= total_budget

# Objective: maximize sum of marginal * segment_spend (diminishing, not flat)
prob += lpSum(marginal[ch][i] * seg[ch][i] for ch, i in segments)

prob.solve(PULP_CBC_CMD(msg=0))  # status 1 == Optimal, else heuristic fallback
```

- **Share bounds**: `min_share`/`max_share` are fractions of the budget enforced as
  variable bounds in the LP and by water-filling in the heuristic. Infeasible
  combinations (`min_share * n > 1`, `max_share * n < 1`, `min > max`) raise
  `ValueError` instead of silently misallocating.
- **Diminishing returns**: each channel's spend range is split into 3 segments whose
  marginal coefficients decline along the saturating curve, so the LP spreads spend
  until marginal returns equalize instead of winner-takes-all.
- **Reporting**: projected lift uses the true `max_lift * (1 - exp(-k * spend))`
  response per channel (averaged, capped at 35%).
- **Transparency**: every result carries `solver` (`pulp_cbc` | `heuristic` | `none`)
  and `status` (`Optimal` | `fallback` | `zero_budget`).
- **Fallback**: missing package, unavailable solver, or non-optimal status returns the
  share-respecting fixed-weight heuristic with exact budget accounting.

Returns:

```python
{
    "total_budget": ...,
    "allocations": {ch: spend},
    "projected_lift_pct": ...,
    "solver": "pulp_cbc",
    "status": "Optimal",
}
```

## 4. Constraints & Business Rules

| Constraint | Default | Configurable |
|------------|---------|-------------|
| Max price change | ±30% | Yes (per business) |
| Min marketing spend | $0 | No |
| Max marketing spend | 2× current | Yes |
| Min staff count | 50% of current | Yes |
| Max staff count | 150% of current | Yes |
| Total budget (allocation mode) | User‑specified | Yes |

## 5. API Endpoints

### `POST /api/optimize`

**Request:**
```json
{
    "store_id": "demo_urban_cafe",
    "mode": "single_lever",
    "lever": "price",
    "range_min": -20,
    "range_max": 20,
    "horizon_days": 30
}
```

**Response:**
```json
{
    "mode": "single_lever",
    "lever": "price",
    "optimal_value": 7.5,
    "optimal_profit": 45230.50,
    "profit_curve": [
        {"value": -20, "profit": 38100.00},
        {"value": -10, "profit": 42500.00},
        {"value": 0, "profit": 43000.00},
        {"value": 7.5, "profit": 45230.50},
        {"value": 20, "profit": 41200.00}
    ],
    "explanation": "The optimal price increase is 7.5%, yielding a projected profit of $45,230 over 30 days — a 5.2% improvement over the current price."
}
```

## 6. Validation

### 6.1 Synthetic Ground‑Truth Test

1. Use the synthetic data generator with known parameters (e.g., `elasticity = −1.2`, `max_lift = 0.30`).
2. Compute the **analytical optimum** by hand:
   - For price: maximize `revenue = volume × price = base_vol × (p / p_base)^ε × p`
   - Analytical optimal price: `p* = p_base × (ε / (ε + 1))` (for constant‑elasticity).
3. Run the optimizer and compare its result against the analytical optimum.

**Pass criterion**: Optimizer finds a profit within **2%** of the analytical maximum.

### 6.2 Convergence Tests

| Test | Input | Expected |
|------|-------|----------|
| Single lever, smooth objective | Price sweep | Clear parabolic profit curve with single peak |
| Multi‑lever, bounded | All three levers | Converges within 200 iterations |
| Budget allocation, 3 channels | $10K budget | Non‑negative allocations summing to budget |
| Edge: zero budget | Marketing = 0 | Returns baseline profit |
| Edge: extreme bounds | Price ±50% | No crash, valid result with warning |

## 7. Performance

| Metric | Target |
|--------|--------|
| Single‑lever sweep (50 steps) | < 1 second |
| Multi‑lever optimization | < 3 seconds |
| Budget allocation (3 channels) | < 0.5 seconds |
