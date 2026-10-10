"""Tests for the natural-language query interface (parser + /api/query mapping)."""
import os

import pytest

try:
    import app.nl_parser as nl

    parse_intent = nl.parse_intent
    parse_intent_with_llm = nl.parse_intent_with_llm
except ImportError:
    pytest.skip("fastapi not installed", allow_module_level=True)


@pytest.fixture(autouse=True)
def force_rules(monkeypatch):
    """Keep parser tests deterministic: never hit a live Gemini call."""
    monkeypatch.setenv("NL_PARSER", "rules")
    yield
    monkeypatch.delenv("NL_PARSER", raising=False)


def test_parse_price_increase():
    i = parse_intent("What if I raise prices 10%?")
    assert i["action"] == "simulate"
    assert i["levers"]["price_change_pct"] == 10.0


def test_parse_price_decrease():
    i = parse_intent("What if we cut prices by 5%?")
    assert i["levers"]["price_change_pct"] == -5.0


def test_parse_marketing_spend():
    i = parse_intent("Spend $300 on marketing")
    assert i["levers"]["marketing_spend"] == 300.0


def test_parse_staffing():
    i = parse_intent("Hire 4 more staff")
    assert i["levers"]["staff_count"] == 4


def test_parse_forecast_action():
    i = parse_intent("Forecast sales for the next 2 weeks")
    assert i["action"] == "forecast"
    assert i["horizon_days"] == 14


def test_parse_forecast_horizon_days():
    i = parse_intent("What will sales look like in 30 days?")
    assert i["horizon_days"] == 30


def test_parse_optimize_action():
    i = parse_intent("What is the best marketing budget?")
    assert i["action"] == "optimize"


def test_parse_optimize_price():
    i = parse_intent("Optimize my price to maximize profit")
    assert i["action"] == "optimize"


def test_parse_budget_allocation_action():
    i = parse_intent("Split $2,000 across social and search")
    assert i["action"] == "optimize"


def test_parse_ambiguous_no_lever():
    i = parse_intent("Should we change something?")
    assert i["action"] == "clarify"


def test_parse_default_store():
    i = parse_intent("What if I raise prices 10%?", default_store_id="demo_online_d2c")
    assert i["store_id"] == "demo_online_d2c"


def test_multi_lever_query():
    i = parse_intent("What if I raise prices 10% and spend $200 on marketing?")
    assert i["levers"]["price_change_pct"] == 10.0
    assert i["levers"]["marketing_spend"] == 200.0


@pytest.mark.parametrize("query,expected", [
    ("Should I cut prices by 8%?", -8.0),
    ("Let's reduce prices 15%", -15.0),
    ("Raise prices 20% and add $500 to ads", 20.0),
])
def test_parse_price_sign(query, expected):
    i = parse_intent(query)
    assert i["levers"]["price_change_pct"] == expected


# --- LLM path: dispatch, normalization, fallback ---


def test_llm_disabled_falls_back_to_rules(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    i = parse_intent_with_llm("What if I raise prices 10%?")
    assert i["levers"]["price_change_pct"] == 10.0


def test_llm_mode_flag(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert nl._llm_enabled() is False
    monkeypatch.setenv("NL_PARSER", "llm")
    assert nl._llm_enabled() is True
    monkeypatch.setenv("NL_PARSER", "rules")
    assert nl._llm_enabled() is False
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("NL_PARSER", "auto")
    assert nl._llm_enabled() is True


def test_llm_missing_package_falls_back(monkeypatch):
    monkeypatch.setenv("NL_PARSER", "llm")
    real_import = __import__

    def fake_import(name, *args, **kwargs):
        if name == "google":
            raise ImportError("no google-genai (simulated)")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", fake_import)
    i = parse_intent_with_llm("What if I raise prices 10%?")
    assert i["levers"]["price_change_pct"] == 10.0


def test_llm_network_error_falls_back(monkeypatch):
    monkeypatch.setenv("NL_PARSER", "llm")

    class BoomClient:
        def __init__(self, **kwargs):
            raise RuntimeError("no network (simulated)")

    monkeypatch.setattr(
        "builtins.__import__",
        fake_google_import(BoomClient),
    )
    i = parse_intent_with_llm("What if I raise prices 10%?")
    assert i["levers"]["price_change_pct"] == 10.0


def fake_google_import(client_cls):
    real_import = __import__

    def fake_import(name, *args, **kwargs):
        if name == "google":
            class FakeGoogle:
                genai = type(
                    "genai",
                    (),
                    {"Client": client_cls, "types": type("types", (), {})},
                )

            return FakeGoogle()
        return real_import(name, *args, **kwargs)

    return fake_import


def test_normalize_llm_output(monkeypatch):
    out = nl._normalize_llm_output(
        {
            "action": "simulate",
            "store_id": "demo_online_d2c",
            "horizon_days": 120,
            "levers": {"price_change_pct": "10", "marketing_spend": None, "staff_count": 3.7},
        },
        "demo_urban_cafe",
    )
    assert out["action"] == "simulate"
    assert out["store_id"] == "demo_online_d2c"
    assert out["horizon_days"] == 90  # clamped
    assert out["levers"]["price_change_pct"] == 10.0
    assert out["levers"]["staff_count"] == 3


def test_normalize_llm_bad_action_and_empty(monkeypatch):
    out = nl._normalize_llm_output(
        {"action": "do_a_barrel_roll", "levers": {}},
        "demo_urban_cafe",
    )
    assert out["action"] == "clarify"  # simulate with no levers → clarify


# --- Endpoint-level mapping tests ---
try:
    from pathlib import Path
    from app.main import app
    HAS_MODEL = Path("models/xgb_model.joblib").exists()
    from fastapi.testclient import TestClient
    client = TestClient(app)
except ImportError:
    client = None


@pytest.mark.skipif(client is None or not HAS_MODEL, reason="api/model unavailable")
def test_query_endpoint_simulate():
    r = client.post("/api/query", json={
        "query": "What if I raise prices 10% and spend $200 on marketing?",
        "store_id": "demo_urban_cafe",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["parsed_action"] == "simulate"
    assert body["parsed_params"]["levers"]["price_change_pct"] == 10.0
    assert "kpi_deltas" in body["result"]


@pytest.mark.skipif(client is None or not HAS_MODEL, reason="api/model unavailable")
def test_query_endpoint_forecast():
    r = client.post("/api/query", json={
        "query": "Forecast sales for the next 2 weeks",
        "store_id": "demo_suburban_retail",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["parsed_action"] == "forecast"
    assert body["result"]["horizon_days"] == 14
    assert len(body["result"]["forecast"]) == 14


@pytest.mark.skipif(client is None or not HAS_MODEL, reason="api/model unavailable")
def test_query_endpoint_optimize():
    r = client.post("/api/query", json={
        "query": "What is the best marketing budget?",
        "store_id": "demo_online_d2c",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["parsed_action"] == "optimize"
    assert body["result"]["mode"] == "multi_lever"


@pytest.mark.skipif(client is None or not HAS_MODEL, reason="api/model unavailable")
def test_query_endpoint_budget_dispatch():
    r = client.post("/api/query", json={
        "query": "Split $2,000 across social and search",
        "store_id": "demo_urban_cafe",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["parsed_action"] == "optimize"
    assert body["result"]["mode"] == "budget_allocation"
    assert sum(body["result"]["allocations"].values()) == pytest.approx(2000.0, rel=1e-6)


@pytest.mark.skipif(client is None or not HAS_MODEL, reason="api/model unavailable")
def test_query_endpoint_optimize_without_budget_stays_multi():
    r = client.post("/api/query", json={
        "query": "What is the best marketing budget?",
        "store_id": "demo_online_d2c",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["parsed_action"] == "optimize"
    assert body["result"]["mode"] == "multi_lever"