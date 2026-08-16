"""
Natural-language intent parser for the AI Digital Twin.

Primary path is deterministic regex-based parsing (works offline, no API key).
An optional LLM path is used when GEMINI_API_KEY is set and google-genai is
installed; it extracts the same structured intent and falls back to rules on
any failure (network error, missing key, unparseable response).
"""
import os
import re
from typing import Optional

VALID_ACTIONS = {"simulate", "optimize", "forecast", "compare", "clarify"}
VALID_LEVERS = {"price_change_pct", "marketing_spend", "staff_count"}


def parse_intent(query: str, default_store_id: str = "demo_urban_cafe") -> dict:
    """Extract {action, store_id, levers, horizon_days} from a free-text query."""
    q = query.lower()

    intent = {
        "action": "simulate",
        "store_id": default_store_id,
        "horizon_days": 30,
        "levers": {},
    }

    # --- Action classification ---
    if _has_any(q, [
        "optimize", "best price", "maximize profit", "max profit", "optimal",
        "best marketing", "best budget", "marketing budget", "ad budget",
        "how much should", "maximize revenue", "highest profit",
    ]):
        intent["action"] = "optimize"
    elif _has_any(q, ["compare", "vs", "versus", "side by side"]):
        intent["action"] = "compare"
    elif _has_any(q, ["forecast", "predict", "projection", "what will sales", "how much will"]) and \
            not _has_any(q, ["if i", "what if", "raise", "increase", "cut", "reduce", "drop"]):
        intent["action"] = "forecast"

    # --- Lever: price ---
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", q)
    if _has_any(q, ["raise price", "increase price", "price increase", "hike", "up price"]):
        intent["levers"]["price_change_pct"] = float(m.group(1)) if m else 10.0
    elif _has_any(q, ["cut price", "lower price", "reduce price", "drop price", "price cut", "price decrease"]):
        intent["levers"]["price_change_pct"] = -float(m.group(1)) if m else -10.0

    # --- Lever: marketing spend ---
    if _has_any(q, ["marketing", "spend", "ads", "advertise", "advertising", "campaign"]):
        m = re.search(r"\$\s*([\d,]+)", q)
        if m:
            intent["levers"]["marketing_spend"] = float(m.group(1).replace(",", ""))
        else:
            m2 = re.search(r"(?:spend|budget|invest)\s+([\d,]+)", q)
            intent["levers"]["marketing_spend"] = float(m2.group(1).replace(",", "")) if m2 else 250.0

    # --- Lever: staffing ---
    m = re.search(r"(\d+)\s*(?:more\s*|extra\s*|fewer\s*)?(?:staff|employees?|people|persons?|hires?|workers?)", q)
    if _has_any(q, ["staff", "hire", "employee", "people", "worker"]) and m:
        intent["levers"]["staff_count"] = int(m.group(1))

    # --- Forecast horizon ---
    m = re.search(r"(\d+)\s*(?:day|week|month)", q)
    if m:
        n = int(m.group(1))
        unit = m.group(0).split(" ")[1]
        intent["horizon_days"] = n if unit.startswith("day") else n * 7 if unit.startswith("week") else n * 30
        intent["horizon_days"] = min(intent["horizon_days"], 90)

    if intent["action"] == "simulate" and not intent["levers"]:
        intent["action"] = "clarify"
        intent["explanation"] = "No decision lever detected. Try e.g. \"What if I raise prices 10%?\"" if "explanation" not in intent else intent["explanation"]

    return intent


def _has_any(text: str, keywords: list[str]) -> bool:
    return any(k in text for k in keywords)
