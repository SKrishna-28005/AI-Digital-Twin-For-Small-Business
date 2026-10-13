"""
Natural-language intent parser for the AI Digital Twin.

Two extraction paths, sharing one output schema:

- Rule-based (`parse_intent`): deterministic regex parsing, works offline with
  no API key. This is the default and the tested path.
- LLM-backed (`parse_intent_with_llm`): uses Gemini (free tier) via the
  `google-genai` SDK to handle complex/paraphrased questions. It is enabled
  only when `GEMINI_API_KEY` is set (or `NL_PARSER=llm`), and it falls back to
  the rule-based path on ANY failure (missing package, network error, invalid
  JSON) so the API never breaks.

Per decision #4, the LLM only *extracts* intent; all numbers come from the
deterministic simulation engine.
"""
import json
import os
import re

VALID_ACTIONS = {"simulate", "optimize", "forecast", "compare", "clarify"}
VALID_LEVERS = {"price_change_pct", "marketing_spend", "staff_count"}

DEFAULT_MODEL = "gemini-2.5-flash"

_SYSTEM_PROMPT = """You extract structured business-decision intent from short questions. \
Return ONLY strict JSON, no prose, matching exactly this shape:
{
  "action": "simulate" | "optimize" | "forecast" | "compare" | "clarify",
  "store_id": string,
  "horizon_days": integer 1..90,
  "levers": {
    "price_change_pct": number | null,
    "marketing_spend": number | null,
    "staff_count": integer | null
  }
}

Rules:
- action: "simulate" if the user changes price/marketing/staffing and asks for impact; \
"optimize" if they ask for the best/recommended setting or budget; "forecast" if they \
just ask for future sales; "compare" for side-by-side choices.
- price_change_pct: PERCENT change, negative for a cut, e.g. +10 for "raise prices 10%", \
-5 for "cut prices 5%".
- marketing_spend: NEW absolute daily spend in dollars (e.g. "spend $300" -> 300; \
"double the budget to $500" -> 500).
- staff_count: NEW total headcount. If the user says to ADD n staff (e.g. "hire 4 more"), \
assume current total is 3 and return the result (7).
- store_id: use one of {demo_online_d2c, demo_urban_cafe, demo_suburban_retail} if \
mentioned, else "demo_online_d2c".
- horizon_days: 30 unless a period is given; convert weeks to days (2 weeks -> 14).
- Do NOT compute outcomes, only extract values. Unknown levers are null.

Examples:
Input: "What if I raise prices 10%?"
Output: {"action":"simulate","store_id":"demo_online_d2c","horizon_days":30,"levers":{"price_change_pct":10.0,"marketing_spend":null,"staff_count":null}}
Input: "Forecast sales for the next 2 weeks"
Output: {"action":"forecast","store_id":"demo_online_d2c","horizon_days":14,"levers":{"price_change_pct":null,"marketing_spend":null,"staff_count":null}}
Input: "What is the best marketing budget?"
Output: {"action":"optimize","store_id":"demo_online_d2c","horizon_days":30,"levers":{"price_change_pct":null,"marketing_spend":null,"staff_count":null}}
Input: "Split $2000 across social and search"
Output: {"action":"optimize","store_id":"demo_online_d2c","horizon_days":30,"levers":{"price_change_pct":null,"marketing_spend":2000.0,"staff_count":null}}
Input: "Spend $300 on marketing and hire 4 more staff"
Output: {"action":"simulate","store_id":"demo_online_d2c","horizon_days":30,"levers":{"price_change_pct":null,"marketing_spend":300.0,"staff_count":7}}"""


def parse_intent(query: str, default_store_id: str = "demo_online_d2c") -> dict:
    """Deterministic rule-based extraction. Always safe to call."""
    q = query.lower()

    intent = {
        "action": "simulate",
        "store_id": default_store_id,
        "horizon_days": 30,
        "levers": {},
    }

    if _has_any(q, [
        "optimize", "best price", "maximize profit", "max profit", "optimal",
        "best marketing", "best budget", "marketing budget", "ad budget",
        "how much should", "maximize revenue", "highest profit",
        "profit will be the max", "profit will be max", "maximum profit",
        "max", "recommend", "suggestion", "inventory",
        "split", "allocate", "allocation", "distribute",
    ]):
        intent["action"] = "optimize"
    elif _has_any(q, ["compare", "vs", "versus", "side by side"]):
        intent["action"] = "compare"
    elif _has_any(q, ["forecast", "predict", "projection", "what will sales", "how much will"]) and \
            not _has_any(q, ["if i", "what if", "raise", "increase", "cut", "reduce", "drop"]):
        intent["action"] = "forecast"

    m = re.search(r"(\d+(?:\.\d+)?)\s*%", q)
    if _has_any(q, ["raise price", "increase price", "price increase", "hike", "up price"]):
        intent["levers"]["price_change_pct"] = float(m.group(1)) if m else 10.0
    elif _has_any(q, ["cut price", "lower price", "reduce price", "drop price", "price cut", "price decrease"]):
        intent["levers"]["price_change_pct"] = -float(m.group(1)) if m else -10.0

    if _has_any(q, ["marketing", "spend", "ads", "advertise", "advertising", "campaign"]):
        m = re.search(r"\$\s*([\d,]+)", q)
        if m:
            intent["levers"]["marketing_spend"] = float(m.group(1).replace(",", ""))
        else:
            m2 = re.search(r"(?:spend|budget|invest)\s+([\d,]+)", q)
            intent["levers"]["marketing_spend"] = float(m2.group(1).replace(",", "")) if m2 else 250.0

    m = re.search(r"(\d+)\s*(?:more\s*|extra\s*|fewer\s*)?(?:staff|employees?|people|persons?|hires?|workers?)", q)
    if _has_any(q, ["staff", "hire", "employee", "people", "worker"]) and m:
        intent["levers"]["staff_count"] = int(m.group(1))

    m = re.search(r"(\d+)\s*(?:day|week|month)", q)
    if m:
        n = int(m.group(1))
        unit = m.group(0).split(" ")[1]
        intent["horizon_days"] = n if unit.startswith("day") else n * 7 if unit.startswith("week") else n * 30
        intent["horizon_days"] = min(intent["horizon_days"], 90)

    if intent["action"] == "simulate" and not intent["levers"]:
        intent["action"] = "clarify"
        intent["explanation"] = 'No decision lever detected. Try e.g. "What if I raise prices 10%?"'

    return intent


def parse_intent_with_llm(query: str, default_store_id: str = "demo_online_d2c") -> dict:
    """LLM-backed extraction with rule-based fallback (never raises)."""
    if not _llm_enabled():
        return parse_intent(query, default_store_id)
    try:
        from google import genai  # optional dependency
    except ImportError:
        return parse_intent(query, default_store_id)

    try:
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
            contents=_SYSTEM_PROMPT + f'\n\nInput: "{query}"\nOutput:',
            config=genai.types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.0,
            ),
        )
        raw = response.text if hasattr(response, "text") else str(response)
        parsed = json.loads(raw)
        return _normalize_llm_output(parsed, default_store_id)
    except Exception:
        # Network error, missing key, rate limit, or invalid JSON → rules.
        return parse_intent(query, default_store_id)


def _normalize_llm_output(parsed: dict, default_store_id: str) -> dict:
    """Validate/clamp the LLM JSON into the shared intent schema."""
    levers_raw = parsed.get("levers") if isinstance(parsed.get("levers"), dict) else {}

    levers: dict = {}
    if "price_change_pct" in levers_raw and levers_raw["price_change_pct"] is not None:
        try:
            levers["price_change_pct"] = float(levers_raw["price_change_pct"])
        except (TypeError, ValueError):
            pass
    if "marketing_spend" in levers_raw and levers_raw["marketing_spend"] is not None:
        try:
            levers["marketing_spend"] = float(levers_raw["marketing_spend"])
        except (TypeError, ValueError):
            pass
    if "staff_count" in levers_raw and levers_raw["staff_count"] is not None:
        try:
            levers["staff_count"] = int(float(levers_raw["staff_count"]))
        except (TypeError, ValueError):
            pass

    if "price_change_pct" in levers:
        levers["price_change_pct"] = max(-90.0, min(200.0, levers["price_change_pct"]))
    if "marketing_spend" in levers:
        levers["marketing_spend"] = max(0.0, levers["marketing_spend"])
    if "staff_count" in levers:
        levers["staff_count"] = max(1, levers["staff_count"])

    action = parsed.get("action", "simulate")
    if action not in VALID_ACTIONS:
        action = "simulate"

    store_id = parsed.get("store_id") or default_store_id
    if not isinstance(store_id, str):
        store_id = default_store_id

    try:
        horizon = int(parsed.get("horizon_days", 30))
    except (TypeError, ValueError):
        horizon = 30
    horizon = max(1, min(90, horizon))

    intent = {
        "action": action,
        "store_id": store_id,
        "horizon_days": horizon,
        "levers": levers,
    }

    if action == "simulate" and not levers:
        intent["action"] = "clarify"
        intent["explanation"] = 'No decision lever detected. Try e.g. "What if I raise prices 10%?"'

    return intent


def _llm_enabled() -> bool:
    mode = os.getenv("NL_PARSER", "").lower()
    if mode == "rules":
        return False
    if mode == "llm":
        return True
    return bool(os.getenv("GEMINI_API_KEY"))


def _has_any(text: str, keywords: list[str]) -> bool:
    return any(k in text for k in keywords)