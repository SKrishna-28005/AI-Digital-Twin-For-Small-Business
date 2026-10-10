"""Product catalog: subscription plans, business templates, and seed data."""
from __future__ import annotations

# --- Subscription plans -----------------------------------------------------
# max_businesses: None means unlimited.
PLANS: dict[str, dict] = {
    "starter": {
        "id": "starter",
        "name": "Starter",
        "price_cents": 1900,
        "tagline": "For a single shop finding its footing.",
        "features": [
            "1 business",
            "30-day forecasts",
            "What-if simulation",
            "Rule-based assistant",
        ],
        "max_businesses": 1,
        "max_horizon_days": 30,
        "capabilities": {"optimize": False, "nl_chat": False, "budget_allocation": False},
    },
    "pro": {
        "id": "pro",
        "name": "Pro",
        "price_cents": 4900,
        "tagline": "For owners running a few locations.",
        "features": [
            "Up to 5 businesses",
            "90-day forecasts",
            "Profit optimization",
            "AI chat assistant",
            "Budget allocation",
        ],
        "max_businesses": 5,
        "max_horizon_days": 90,
        "capabilities": {"optimize": True, "nl_chat": True, "budget_allocation": True},
    },
    "business": {
        "id": "business",
        "name": "Business",
        "price_cents": 9900,
        "tagline": "For multi-store operators and teams.",
        "features": [
            "Unlimited businesses",
            "90-day forecasts",
            "Everything in Pro",
            "Priority support",
        ],
        "max_businesses": None,
        "max_horizon_days": 90,
        "capabilities": {"optimize": True, "nl_chat": True, "budget_allocation": True},
    },
}

PLAN_ORDER = ["starter", "pro", "business"]


def plan_features(plan_id: str, status: str) -> dict:
    """Resolve effective entitlements for a plan + subscription status."""
    plan = PLANS.get(plan_id)
    if plan is None:
        return {"plan": "none", "status": status, "max_businesses": 0, "max_horizon_days": 7,
                "capabilities": {"optimize": False, "nl_chat": False, "budget_allocation": False}}
    active = status in ("trialing", "active")
    return {
        "plan": plan_id,
        "status": status,
        "max_businesses": plan["max_businesses"] if active else 0,
        "max_horizon_days": plan["max_horizon_days"] if active else 7,
        "capabilities": plan["capabilities"] if active else {
            "optimize": False, "nl_chat": False, "budget_allocation": False
        },
    }


# --- Business templates -----------------------------------------------------
BUSINESS_TEMPLATES: dict[str, dict] = {
    "cafe": {
        "business_type": "cafe",
        "label": "Cafe / restaurant",
        "base_price": 6.5,
        "price_elasticity": -1.35,
        "base_marketing_spend": 120.0,
        "marketing_max_lift": 0.55,
        "marketing_k": 260.0,
        "base_staff_count": 4,
        "staff_productivity": 45.0,
        "wage_per_employee": 130.0,
        "fixed_costs": 340.0,
        "cogs_ratio": 0.32,
    },
    "retail": {
        "business_type": "retail",
        "label": "Retail store",
        "base_price": 24.0,
        "price_elasticity": -1.0,
        "base_marketing_spend": 200.0,
        "marketing_max_lift": 0.45,
        "marketing_k": 420.0,
        "base_staff_count": 6,
        "staff_productivity": 60.0,
        "wage_per_employee": 150.0,
        "fixed_costs": 700.0,
        "cogs_ratio": 0.42,
    },
    "online": {
        "business_type": "online",
        "label": "Online / D2C",
        "base_price": 32.0,
        "price_elasticity": -0.85,
        "base_marketing_spend": 300.0,
        "marketing_max_lift": 0.75,
        "marketing_k": 520.0,
        "base_staff_count": 3,
        "staff_productivity": 90.0,
        "wage_per_employee": 160.0,
        "fixed_costs": 480.0,
        "cogs_ratio": 0.38,
    },
    "generic": {
        "business_type": "generic",
        "label": "Small business",
        "base_price": 15.0,
        "price_elasticity": -1.1,
        "base_marketing_spend": 150.0,
        "marketing_max_lift": 0.5,
        "marketing_k": 350.0,
        "base_staff_count": 4,
        "staff_productivity": 50.0,
        "wage_per_employee": 140.0,
        "fixed_costs": 400.0,
        "cogs_ratio": 0.35,
    },
}


def template_to_config(business_type: str) -> dict:
    tpl = BUSINESS_TEMPLATES.get(business_type, BUSINESS_TEMPLATES["generic"])
    return {k: v for k, v in tpl.items() if k != "label"}


# --- Seed businesses for a new account ---------------------------------------
# store_id values match the demo stores so trained forecasts are available.
SEED_BUSINESSES: list[dict] = [
    {
        "store_id": "demo_urban_cafe",
        "name": "Urban Cafe",
        "region": "Downtown",
        "business_type": "cafe",
        "base_price": 6.5,
        "price_elasticity": -1.4,
        "base_marketing_spend": 150.0,
        "marketing_max_lift": 0.6,
        "marketing_k": 300.0,
        "base_staff_count": 2,
        "staff_productivity": 45.0,
        "wage_per_employee": 120.0,
        "fixed_costs": 350.0,
        "cogs_ratio": 0.32,
    },
    {
        "store_id": "demo_suburban_retail",
        "name": "Suburban Retail",
        "region": "Northside",
        "business_type": "retail",
        "base_price": 25.0,
        "price_elasticity": -1.05,
        "base_marketing_spend": 220.0,
        "marketing_max_lift": 0.5,
        "marketing_k": 450.0,
        "base_staff_count": 6,
        "staff_productivity": 60.0,
        "wage_per_employee": 150.0,
        "fixed_costs": 720.0,
        "cogs_ratio": 0.42,
    },
    {
        "store_id": "demo_online_d2c",
        "name": "Online D2C",
        "region": "Nationwide",
        "business_type": "online",
        "base_price": 32.0,
        "price_elasticity": -0.9,
        "base_marketing_spend": 300.0,
        "marketing_max_lift": 0.8,
        "marketing_k": 520.0,
        "base_staff_count": 3,
        "staff_productivity": 90.0,
        "wage_per_employee": 160.0,
        "fixed_costs": 480.0,
        "cogs_ratio": 0.38,
    },
]
