"""Tests for the natural-language query interface (parser + /api/query mapping)."""
import pytest

try:
    from app.nl_parser import parse_intent
except ImportError:
    pytest.skip("fastapi not installed", allow_module_level=True)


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