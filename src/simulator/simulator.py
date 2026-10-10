import math
import numpy as np
import pandas as pd

DEFAULT_DEMO_BUSINESSES = {
    "demo_urban_cafe": {
        "business_id": "demo_urban_cafe",
        "name": "Urban Café",
        "vertical": "Restaurant",
        "region": "North",
        "base_price": 12.50,
        "price_elasticity": -1.5,
        "base_marketing_spend": 60.0,
        "marketing_max_lift": 0.35,
        "marketing_k": 0.0004,
        "base_staff_count": 2,
        "staff_productivity": 45.0,
        "wage_per_employee": 90.0,
        "fixed_costs": 80.0,
        "cogs_ratio": 0.30
    },
    "demo_suburban_retail": {
        "business_id": "demo_suburban_retail",
        "name": "Suburban Retail Store",
        "vertical": "Retail",
        "region": "South",
        "base_price": 45.00,
        "price_elasticity": -0.8,
        "base_marketing_spend": 120.0,
        "marketing_max_lift": 0.20,
        "marketing_k": 0.0003,
        "base_staff_count": 3,
        "staff_productivity": 30.0,
        "wage_per_employee": 120.0,
        "fixed_costs": 220.0,
        "cogs_ratio": 0.50
    },
    "demo_online_d2c": {
        "business_id": "demo_online_d2c",
        "name": "Online D2C Brand",
        "vertical": "E-commerce",
        "region": "Global",
        "base_price": 29.99,
        "price_elasticity": -1.8,
        "base_marketing_spend": 300.0,
        "marketing_max_lift": 0.40,
        "marketing_k": 0.0005,
        "base_staff_count": 2,
        "staff_productivity": 60.0,
        "wage_per_employee": 130.0,
        "fixed_costs": 260.0,
        "cogs_ratio": 0.35
    }
}


def compute_price_effect(price_new: float, price_base: float, elasticity: float) -> tuple[float, float]:
    """
    Calculate price effect on volume and revenue using constant-elasticity demand curve.
    Returns (volume_multiplier, price_ratio).
    """
    if price_new <= 0 or price_base <= 0:
        raise ValueError("Prices must be strictly positive.")

    price_ratio = price_new / price_base
    volume_multiplier = price_ratio ** elasticity
    return volume_multiplier, price_ratio


def compute_marketing_effect(spend_new: float, spend_base: float, max_lift: float = 0.30, k: float = 0.0005) -> float:
    """
    Calculate marketing effect on sales using a saturating response curve.
    Returns relative sales multiplier.
    """
    if spend_new < 0 or spend_base < 0:
        raise ValueError("Marketing spend cannot be negative.")

    lift_new = max_lift * (1.0 - math.exp(-k * spend_new))
    lift_base = max_lift * (1.0 - math.exp(-k * spend_base))
    
    return (1.0 + lift_new) / (1.0 + lift_base)


def compute_staffing_effect(staff_count: int, demand_units: float, productivity: float = 45.0) -> float:
    """
    Calculate staffing effect on sales based on capacity limits and service quality.
    Returns sales capacity multiplier.
    """
    if staff_count <= 0:
        return 0.0
    if demand_units <= 0:
        return 1.0

    capacity = staff_count * productivity
    if capacity < demand_units:
        # Soft cap (prevents flat lines): handle capacity + 20% of excess via rushing
        served = capacity + (demand_units - capacity) * 0.2
        return served / demand_units
    elif capacity > 1.1 * demand_units:
        # Overstaffing minor boost (service quality) with diminishing returns
        return 1.0 + 0.02 * ((capacity / demand_units) - 1.1)
    else:
        return 1.0


def compute_costs(staff_count: int, marketing_spend: float, wage_per_employee: float = 180.0, fixed_costs: float = 800.0) -> float:
    """Calculate total operational costs (fixed + labor + marketing)."""
    return fixed_costs + (staff_count * wage_per_employee) + marketing_spend


def simulate(
    baseline_sales: float | list[float] | np.ndarray,
    price_change_pct: float = 0.0,
    marketing_spend_new: float | None = None,
    staff_count_new: int | None = None,
    business_config: dict | None = None,
    historical_df: pd.DataFrame | None = None,
    spend_history: list[float] | None = None,
    lift_history: list[float] | None = None
) -> dict:
    """
    Core Digital Twin Simulator function.
    Adjusts baseline forecast according to price, marketing, and staffing levers.
    Optionally calibrates price elasticity and marketing saturation parameters dynamically from historical data.
    """
    if business_config is None:
        business_config = DEFAULT_DEMO_BUSINESSES["demo_urban_cafe"].copy()
    else:
        business_config = business_config.copy()

    if historical_df is not None or (spend_history is not None and lift_history is not None):
        try:
            from src.simulator.calibrator import calibrate_business_config
        except ImportError:
            from calibrator import calibrate_business_config

        business_config = calibrate_business_config(
            data_df=historical_df,
            spend_history=spend_history,
            lift_history=lift_history,
            business_config=business_config
        )

    base_price = business_config.get("base_price", 10.0)
    elasticity = business_config.get("price_elasticity", -1.2)
    base_marketing = business_config.get("base_marketing_spend", 1000.0)
    max_lift = business_config.get("marketing_max_lift", 0.30)
    k_val = business_config.get("marketing_k", 0.0005)

    base_staff = business_config.get("base_staff_count", 10)
    prod = business_config.get("staff_productivity", 45.0)
    wage = business_config.get("wage_per_employee", 180.0)
    fixed = business_config.get("fixed_costs", 500.0)

    price_new = base_price * (1.0 + (price_change_pct / 100.0))
    mkt_new = marketing_spend_new if marketing_spend_new is not None else base_marketing
    staff_new = staff_count_new if staff_count_new is not None else base_staff

    # 1. Compute individual lever effects
    vol_mult, price_ratio = compute_price_effect(price_new, base_price, elasticity)
    p_effect = vol_mult * price_ratio  # Revenue multiplier from price change
    m_effect = compute_marketing_effect(mkt_new, base_marketing, max_lift, k_val)

    # 2. Apply combined effects to baseline forecast
    if isinstance(baseline_sales, (int, float)):
        base_arr = np.array([float(baseline_sales)])
    else:
        base_arr = np.array(baseline_sales, dtype=float)

    adjusted_sales = []
    adjusted_profits = []
    baseline_profits = []

    base_cost = compute_costs(base_staff, base_marketing, wage, fixed)
    new_cost = compute_costs(staff_new, mkt_new, wage, fixed)

    cogs_ratio = float(business_config.get("cogs_ratio", 0.30))
    unit_cost = base_price * cogs_ratio

    for b_sales in base_arr:
        # Expected baseline volume units
        base_demand_units = b_sales / base_price if base_price > 0 else b_sales
        
        # New demand units before staffing constraints
        new_demand_units = base_demand_units * vol_mult * m_effect
        
        s_effect = compute_staffing_effect(staff_new, new_demand_units, prod)

        adj_units = new_demand_units * s_effect
        adj_s = adj_units * price_new
        
        adj_cogs = adj_units * unit_cost
        base_cogs = base_demand_units * unit_cost

        adj_p = adj_s - new_cost - adj_cogs
        base_p = b_sales - base_cost - base_cogs

        adjusted_sales.append(round(float(adj_s), 2))
        adjusted_profits.append(round(float(adj_p), 2))
        baseline_profits.append(round(float(base_p), 2))

    tot_base_sales = float(np.sum(base_arr))
    tot_adj_sales = float(np.sum(adjusted_sales))
    tot_base_profit = float(np.sum(baseline_profits))
    tot_adj_profit = float(np.sum(adjusted_profits))

    rev_change_pct = ((tot_adj_sales - tot_base_sales) / tot_base_sales * 100.0) if tot_base_sales > 0 else 0.0
    profit_change_pct = ((tot_adj_profit - tot_base_profit) / abs(tot_base_profit) * 100.0) if tot_base_profit != 0 else 0.0
    vol_change_pct = (vol_mult - 1.0) * 100.0

    # Plain-English Explanation
    explanations = []
    if price_change_pct != 0:
        dir_str = "increased" if price_change_pct > 0 else "decreased"
        explanations.append(f"Price was {dir_str} by {abs(price_change_pct):.1f}%, altering demand volume by {vol_change_pct:+.1f}%.")
    if mkt_new != base_marketing:
        mkt_diff = mkt_new - base_marketing
        mkt_dir = "increased" if mkt_diff > 0 else "reduced"
        explanations.append(f"Marketing budget was {mkt_dir} by ${abs(mkt_diff):,.2f}, resulting in a {((m_effect-1)*100):+.1f}% marketing lift.")
    if staff_new != base_staff:
        staff_diff = staff_new - base_staff
        staff_disp = f"{int(staff_diff):+d}" if float(staff_diff).is_integer() else f"{staff_diff:+.1f}"
        explanations.append(f"Staffing was adjusted by {staff_disp} employee(s).")

    explanation_str = " ".join(explanations) if explanations else "No decision levers modified; baseline forecast preserved."

    return {
        "baseline_total_sales": round(tot_base_sales, 2),
        "adjusted_total_sales": round(tot_adj_sales, 2),
        "baseline_total_profit": round(tot_base_profit, 2),
        "adjusted_total_profit": round(tot_adj_profit, 2),
        "adjusted_sales": adjusted_sales,
        "adjusted_profit": adjusted_profits,
        "kpi_deltas": {
            "revenue_change_pct": round(rev_change_pct, 2),
            "profit_change_pct": round(profit_change_pct, 2),
            "volume_change_pct": round(vol_change_pct, 2)
        },
        "lever_effects": {
            "price_effect": round(p_effect, 4),
            "marketing_effect": round(m_effect, 4),
            "staffing_effect": round(float(np.mean([compute_staffing_effect(staff_new, (b/base_price if base_price > 0 else b) * vol_mult * m_effect, prod) for b in base_arr])), 4)
        },
        "explanation": explanation_str
    }
