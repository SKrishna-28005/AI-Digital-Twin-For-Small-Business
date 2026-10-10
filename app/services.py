"""Service layer: orchestrates forecast / simulate / optimize engines for the API."""
import re

from fastapi import HTTPException
from src.simulator.simulator import DEFAULT_DEMO_BUSINESSES, simulate
from src.optimization.optimizer import (
    optimize_single_lever,
    optimize_multi_lever,
    optimize_budget_allocation,
)
from src.forecasting.inference import forecast as run_forecast
from app.nl_parser import parse_intent_with_llm


def get_businesses() -> list[dict]:
    return [cfg for cfg in DEFAULT_DEMO_BUSINESSES.values()]


def get_business(business_id: str) -> dict:
    cfg = DEFAULT_DEMO_BUSINESSES.get(business_id)
    if cfg is None:
        raise HTTPException(status_code=404, detail=f"Business not found: {business_id}")
    return cfg


def _check_business(store_id: str) -> dict:
    cfg = DEFAULT_DEMO_BUSINESSES.get(store_id)
    if cfg is None:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown business '{store_id}'. Known businesses: {list(DEFAULT_DEMO_BUSINESSES)}",
        )
    return cfg


def baseline_forecast(store_id: str, horizon_days: int) -> list[dict]:
    try:
        return run_forecast(store_id=store_id, horizon_days=horizon_days)
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Forecast model not trained. Run `python src/forecasting/forecasting_engine.py` first. ({e})",
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))


def run_simulation(store_id: str, price_change_pct: float, marketing_spend, staff_count, horizon_days: int) -> dict:
    cfg = _check_business(store_id)
    base_fc = baseline_forecast(store_id, horizon_days)
    baseline_arr = [p["predicted_sales"] for p in base_fc]

    res = simulate(
        baseline_sales=baseline_arr,
        price_change_pct=price_change_pct,
        marketing_spend_new=marketing_spend,
        staff_count_new=staff_count,
        business_config=cfg,
    )

    adjusted = [
        {"date": p["date"], "adjusted_sales": s, "adjusted_profit": prof}
        for p, s, prof in zip(base_fc, res["adjusted_sales"], res["adjusted_profit"])
    ]

    return {
        "store_id": store_id,
        "price_change_pct": price_change_pct,
        "marketing_spend": marketing_spend if marketing_spend is not None else cfg["base_marketing_spend"],
        "staff_count": staff_count if staff_count is not None else cfg["base_staff_count"],
        "baseline_forecast": base_fc,
        "adjusted_forecast": adjusted,
        "kpi_deltas": res["kpi_deltas"],
        "lever_effects": res["lever_effects"],
        "explanation": res["explanation"],
    }


def run_optimization(
    store_id: str,
    mode: str,
    lever,
    range_min,
    range_max,
    total_budget,
    channels,
    horizon_days: int,
    channel_params=None,
    min_share=None,
    max_share=None,
) -> dict:
    cfg = _check_business(store_id)
    baseline_arr = [p["predicted_sales"] for p in baseline_forecast(store_id, horizon_days)]

    if mode == "single_lever":
        if lever not in ("price", "marketing", "staffing"):
            raise HTTPException(status_code=400, detail="single_lever requires lever in {price, marketing, staffing}")
        res = optimize_single_lever(
            lever=lever,
            baseline_sales=baseline_arr,
            business_config=cfg,
            range_min=range_min,
            range_max=range_max,
        )
        return {
            "mode": mode,
            "optimal_value": res["optimal_value"],
            "optimal_profit": res["optimal_profit"],
            "profit_curve": res["profit_curve"],
            "allocations": None,
            "detail": {"lever": res["lever"]},
            "explanation": (
                f"Best {lever} setting found: {res['optimal_value']} "
                f"(projected profit ${res['optimal_profit']:,.0f})."
            ),
        }

    if mode == "multi_lever":
        res = optimize_multi_lever(baseline_sales=baseline_arr, business_config=cfg)
        return {
            "mode": mode,
            "optimal_value": res["optimal_price_change_pct"],
            "optimal_profit": res["optimal_profit"],
            "profit_curve": [],
            "allocations": None,
            "detail": {
                "optimal_price_change_pct": res["optimal_price_change_pct"],
                "optimal_marketing_spend": res["optimal_marketing_spend"],
                "optimal_staff_count": res["optimal_staff_count"],
                "optimal_revenue": res["optimal_revenue"],
                "kpi_deltas": res["kpi_deltas"],
                "converged": res["converged"],
            },
            "explanation": (
                f"Recommended: price {res['optimal_price_change_pct']:+.1f}%, "
                f"marketing ${res['optimal_marketing_spend']:,.0f}, "
                f"{res['optimal_staff_count']} staff → profit ${res['optimal_profit']:,.0f}."
            ),
        }

    if mode == "budget_allocation":
        if total_budget is None:
            raise HTTPException(status_code=400, detail="budget_allocation requires total_budget")
        try:
            res = optimize_budget_allocation(
                total_budget=total_budget,
                channels=channels,
                business_config=cfg,
                channel_params=channel_params,
                min_share=0.0 if min_share is None else min_share,
                max_share=1.0 if max_share is None else max_share,
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        explanation = (
            f"${total_budget:,.0f} split across {len(res['allocations'])} channels "
            f"→ projected lift {res['projected_lift_pct']:.1f}%."
        )
        if res.get("solver") == "heuristic":
            explanation += " (solver unavailable — heuristic split applied)."
        return {
            "mode": mode,
            "optimal_value": None,
            "optimal_profit": None,
            "profit_curve": [],
            "allocations": res["allocations"],
            "detail": {
                "projected_lift_pct": res["projected_lift_pct"],
                "solver": res.get("solver"),
                "status": res.get("status"),
            },
            "explanation": explanation,
        }

    raise HTTPException(status_code=400, detail=f"Unsupported mode: {mode}")


def _detect_budget_request(query: str, levers: dict):
    """Detect explicit budget-allocation requests; None when absent or unpriced.

    Only fires on an explicit dollar amount plus allocation language, so open
    questions like "What is the best marketing budget?" still take the
    multi_lever path instead of splitting a guessed default.
    """
    q = query.lower()
    m = re.search(r"\$\s*([\d,]+)", q)
    if not m:
        return None
    total = float(m.group(1).replace(",", ""))
    if total <= 0:
        return None
    has_alloc_words = any(
        k in q for k in ("budget", "allocate", "allocation", "split", "spread", "across", "channel")
    )
    channel_words = {
        "social": "social_media",
        "search": "search_ads",
        "print": "local_print",
        "email": "email",
    }
    channels: list[str] = []
    for word, ch in channel_words.items():
        if word in q and ch not in channels:
            channels.append(ch)
    if not has_alloc_words and not channels:
        return None
    return {"total_budget": total, "channels": channels or None}


def run_query(query: str, store_id: str) -> dict:
    intent = parse_intent_with_llm(query, default_store_id=store_id)
    action = intent["action"]
    levers = intent.get("levers", {})
    horizon = intent.get("horizon_days", 30)
    known = list(DEFAULT_DEMO_BUSINESSES)

    if intent.get("store_id", store_id) not in known and action != "forecast":
        intent["store_id"] = store_id

    if action == "clarify" or action == "compare":
        return {
            "parsed_action": action,
            "parsed_params": intent,
            "result": {},
            "explanation": intent.get(
                "explanation",
                "Side-by-side comparison is a stretch goal; try 'simulate', 'optimize', or 'forecast'.",
            ),
        }

    if action == "forecast":
        result = baseline_forecast(intent["store_id"], horizon)
        return {
            "parsed_action": action,
            "parsed_params": intent,
            "result": {
                "store_id": intent["store_id"],
                "model": "xgboost",
                "horizon_days": horizon,
                "forecast": result,
            },
            "explanation": f"Baseline {horizon}-day forecast for {intent['store_id']}.",
        }

    if action == "optimize":
        budget_req = _detect_budget_request(query, levers)
        if budget_req is not None:
            budget_res = run_optimization(
                store_id=intent["store_id"],
                mode="budget_allocation",
                lever=None, range_min=None, range_max=None,
                total_budget=budget_req["total_budget"],
                channels=budget_req["channels"],
                horizon_days=horizon,
            )
            return {
                "parsed_action": action,
                "parsed_params": {**intent, "budget_request": budget_req},
                "result": budget_res,
                "explanation": budget_res["explanation"],
            }
        result = run_optimization(
            store_id=intent["store_id"],
            mode="multi_lever",
            lever=None, range_min=None, range_max=None,
            total_budget=levers.get("marketing_spend"),
            channels=None,
            horizon_days=horizon,
        )
        detail = result.get("detail", {})
        opt_price = detail.get("optimal_price_change_pct", 0.0)
        opt_marketing = detail.get("optimal_marketing_spend")
        opt_staff = detail.get("optimal_staff_count")

        sim_res = run_simulation(
            store_id=intent["store_id"],
            price_change_pct=opt_price,
            marketing_spend=opt_marketing,
            staff_count=opt_staff,
            horizon_days=horizon,
        )
        result["simulation"] = sim_res

        return {
            "parsed_action": action,
            "parsed_params": intent,
            "result": result,
            "explanation": result["explanation"],
        }

    # default: simulate
    result = run_simulation(
        store_id=intent["store_id"],
        price_change_pct=levers.get("price_change_pct", 0.0),
        marketing_spend=levers.get("marketing_spend"),
        staff_count=levers.get("staff_count"),
        horizon_days=horizon,
    )
    return {
        "parsed_action": action,
        "parsed_params": intent,
        "result": result,
        "explanation": result["explanation"],
    }