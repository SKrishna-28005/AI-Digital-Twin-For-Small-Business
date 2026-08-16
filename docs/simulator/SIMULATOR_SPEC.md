# Decision‑Impact Simulator Specification

## 1. Overview

The simulator is the **core "digital twin" logic**. It takes a baseline forecast and adjusts it based on hypothetical business decisions (price changes, marketing spend, staffing levels). All adjustments use **transparent, deterministic math** — not black‑box ML — so results are auditable and immune to hallucination.

## 2. Design Principles

1. **Transparency**: Every formula is explicit and documented. An examiner can verify the math by hand.
2. **Composability**: Multiple levers can be applied simultaneously via multiplicative combination.
3. **Configurability**: All parameters are tunable per demo business, with literature‑sourced defaults.
4. **Testability**: Validated against synthetic data with known ground‑truth parameters.

## 3. Lever Specifications

### 3.1 Price Lever — Constant‑Elasticity Demand Curve

**Formula:**
```
volume_new = volume_base × (price_new / price_base) ^ elasticity
revenue_new = volume_new × price_new
```

**Parameters:**

| Parameter | Symbol | Default | Range | Source |
|-----------|--------|---------|-------|--------|
| Price elasticity | `ε` | −1.2 | −0.5 to −2.0 | Andreyeva et al. (2010), retail economics |
| Base price | `price_base` | Per store config | — | Historical average |
| Base volume | `volume_base` | Per store config | — | Forecast baseline |

**Behavior:**
- `ε = −1.0`: Unit elastic — revenue unchanged.
- `|ε| > 1`: Elastic — price ↑ → revenue ↓ (price‑sensitive goods).
- `|ε| < 1`: Inelastic — price ↑ → revenue ↑ (essentials, luxury).

**Edge cases:**
- `price_new <= 0`: Rejected with error.
- `price_change > 50%`: Warning flag (extreme scenario).

---

### 3.2 Marketing Lever — Saturating Response Curve

**Formula:**
```
lift = max_lift × (1 − e^(−k × spend))
adjusted_sales = baseline_sales × (1 + lift)
```

**Parameters:**

| Parameter | Symbol | Default | Range | Source |
|-----------|--------|---------|-------|--------|
| Maximum lift | `max_lift` | 0.30 (30%) | 0.10 – 0.50 | Marketing mix models |
| Saturation constant | `k` | 0.0005 | 0.0001 – 0.001 | Calibrated to spend range |
| Current spend | `spend_base` | Per store config | — | Historical average |
| New spend | `spend_new` | User input | ≥ 0 | — |

**Behavior:**
- At `spend = 0`: No lift (lift = 0).
- As `spend → ∞`: Lift approaches `max_lift` asymptotically (diminishing returns).
- The marginal return of each additional dollar decreases.

**Implementation note:**
```python
def marketing_effect(spend_new: float, spend_base: float,
                     max_lift: float = 0.30, k: float = 0.0005) -> float:
    lift_new  = max_lift * (1 - math.exp(-k * spend_new))
    lift_base = max_lift * (1 - math.exp(-k * spend_base))
    return (1 + lift_new) / (1 + lift_base)  # relative change
```

---

### 3.3 Staffing Lever — Productivity Curve with Queueing Penalty

**Formula:**
```
capacity = staff_count × productivity_per_employee
if capacity >= demand:
    staffing_effect = 1.0  # fully served
else:
    staffing_effect = capacity / demand  # unmet demand penalty
    
# Overstaffing has diminishing returns beyond 110% capacity:
if capacity > 1.1 × demand:
    staffing_effect = 1.0 + 0.02 × (capacity / demand - 1.1)  # marginal service quality boost
```

**Parameters:**

| Parameter | Symbol | Default | Range | Source |
|-----------|--------|---------|-------|--------|
| Productivity per employee | `prod` | 50 units/day | 20 – 100 | Industry benchmarks |
| Understaffing threshold | — | When `capacity < demand` | — | — |
| Overstaffing diminishing factor | 0.02 | 0.01 – 0.05 | Calibrated |
| Current staff count | `staff_base` | Per store config | — | Historical average |

**Behavior:**
- Understaffed: Sales capped at capacity (lost sales due to long waits).
- Adequately staffed: No penalty.
- Overstaffed: Marginal improvement in service quality, but with diminishing returns.

---

## 4. Combined Multi‑Lever Simulation

**Formula:**
```
adjusted_sales = baseline_sales × price_effect × marketing_effect × staffing_effect
adjusted_profit = adjusted_sales − costs(staff_count, marketing_spend)
```

**Cost model:**
```python
def compute_costs(staff_count: int, marketing_spend: float,
                  wage_per_employee: float = 200.0,  # daily
                  fixed_costs: float = 1000.0) -> float:
    return fixed_costs + (staff_count * wage_per_employee) + marketing_spend
```

### API Signature

```python
def simulate(
    baseline_forecast: list[dict],   # [{ date, predicted_sales }]
    price_change_pct: float = 0.0,
    marketing_spend_new: float | None = None,
    staff_count_new: int | None = None,
    business_config: dict = DEFAULT_CONFIG,
) -> dict:
    """
    Returns:
    {
        "adjusted_forecast": [{ date, adjusted_sales, adjusted_profit }],
        "kpi_deltas": {
            "revenue_change_pct": float,
            "profit_change_pct": float,
            "volume_change_pct": float,
        },
        "explanation": str,  # plain-English summary
        "lever_effects": {
            "price_effect": float,
            "marketing_effect": float,
            "staffing_effect": float,
        }
    }
    """
```

## 5. Business Configuration

Each demo business has a JSON config. Cost parameters (`base_marketing_spend`,
`staff_count`, `wage_per_employee`, `fixed_costs`) are **daily** figures
consistent with the sales scale produced by the forecasting engine (~$900/day
café, ~$2,100/day retail, ~$2,600/day D2C), so baseline profit is positive and
marginally thin (a realistic small-business profile):

```json
{
    "business_id": "demo_urban_cafe",
    "name": "Urban Café",
    "region": "North",
    "base_price": 12.50,
    "price_elasticity": -1.5,
    "base_marketing_spend": 120,
    "marketing_max_lift": 0.35,
    "marketing_k": 0.0004,
    "base_staff_count": 3,
    "staff_productivity": 45,
    "wage_per_employee": 120,
    "fixed_costs": 180
}
```

### Demo Businesses

| Business | Vertical | Elasticity | Marketing Sensitivity | Staff Dependency | Daily Cost (~) |
|----------|----------|-----------|----------------------|------------------|----------------|
| Urban Café | Restaurant | −1.5 (elastic) | High (max_lift=0.35) | High (service‑driven) | $660 |
| Suburban Retail Store | Retail | −0.8 (inelastic) | Medium (max_lift=0.20) | Medium | $950 |
| Online D2C Brand | E‑commerce | −1.8 (very elastic) | High (max_lift=0.40) | Low (automated) | $1,020 |

## 6. Synthetic Data Validation

### 6.1 Validation Approach

1. Generate synthetic data with **known** elasticity, marketing response, and staffing parameters.
2. Feed the synthetic data through the simulator.
3. Compare simulator output against the **analytical ground truth**.
4. Success criterion: simulator recovers the known parameters within 5 % error.

### 6.2 Test Cases

| Test | Input | Expected Output | Pass Criterion |
|------|-------|-----------------|----------------|
| Price +10%, ε=−1.2 | `price_change=10%` | Volume −12%, Revenue −3.2% | Within 0.5% of analytical |
| Marketing 2× spend | `spend_new = 2 × base` | Lift matches saturating curve | Within 2% of formula |
| Staff −20% (understaffed) | `staff_count = 0.8 × base` | Sales capped at new capacity | Exact match |
| Combined all levers | All three changed | Multiplicative combination | Within 5% of hand calc |
| Zero marketing | `spend_new = 0` | Sales = baseline × price_effect × staffing_effect | Exact |
| Extreme price +50% | `price_change=50%` | Warning flag + valid result | Warning issued |

### 6.3 Unit Test Template

```python
def test_price_elasticity():
    baseline = [{"date": "2024-01-01", "predicted_sales": 1000}]
    config = {"base_price": 10.0, "price_elasticity": -1.2}
    result = simulate(baseline, price_change_pct=10.0, business_config=config)
    
    expected_volume_change = (1.10 ** -1.2) - 1  # ≈ -11.4%
    actual_volume_change = result["kpi_deltas"]["volume_change_pct"] / 100
    assert abs(actual_volume_change - expected_volume_change) < 0.005
```

## 7. Explanation Generation

The simulator produces a plain‑English explanation for each result:

**Template:**
```
"Raising prices by {price_change}% is expected to {increase/decrease} revenue by
{revenue_delta}% due to a price elasticity of {elasticity}. Volume would
{increase/decrease} by {volume_delta}%. {Marketing sentence if applicable.}
{Staffing sentence if applicable.} Net profit is projected to {change} by
{profit_delta}%."
```

**Example output:**
> "Raising prices by 10% is expected to decrease revenue by 3.2% due to a price elasticity of −1.2. Volume would decrease by 11.4%. Increasing marketing spend by 20% adds a 5.8% sales lift, partially offsetting the price effect. Net profit is projected to increase by 1.9%."
