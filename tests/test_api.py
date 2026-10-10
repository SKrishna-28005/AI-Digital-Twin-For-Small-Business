"""API endpoint tests for the FastAPI backend (FastAPI TestClient)."""
import pytest

HAS_MODEL = True
try:
    from pathlib import Path
    from app.main import app
    HAS_MODEL = Path("models/xgb_model.joblib").exists()
except ImportError:
    pytest.skip("fastapi not installed", allow_module_level=True)

from fastapi.testclient import TestClient

client = TestClient(app)

KNOWN_BUSINESS = "demo_urban_cafe"
UNKNOWN_BUSINESS = "syn_does_not_exist"


@pytest.fixture(scope="module")
def businesses():
    r = client.get("/api/businesses")
    assert r.status_code == 200
    return r.json()


def test_health():
    assert client.get("/api/health").json()["status"] == "ok"


def test_list_businesses(businesses):
    ids = {b["business_id"] for b in businesses}
    assert {"demo_urban_cafe", "demo_suburban_retail", "demo_online_d2c"} <= ids


def test_get_business_schema(businesses):
    b = businesses[0]
    for key in ("business_id", "base_price", "price_elasticity", "base_marketing_spend",
                "base_staff_count", "staff_productivity", "wage_per_employee", "fixed_costs"):
        assert key in b, f"missing field {key}"


def test_get_business_404():
    assert client.get(f"/api/businesses/{UNKNOWN_BUSINESS}").status_code == 404


@pytest.mark.skipif(not HAS_MODEL, reason="model not trained")
def test_forecast_endpoint():
    r = client.get("/api/forecast/demo_urban_cafe", params={"horizon_days": 14})
    assert r.status_code == 200
    body = r.json()
    assert body["model"] == "xgboost"
    assert body["horizon_days"] == 14
    assert len(body["forecast"]) == 14
    first = body["forecast"][0]
    assert {"date", "predicted_sales", "lower_bound", "upper_bound"} <= set(first)


def test_forecast_horizon_validation():
    r = client.get("/api/forecast/demo_urban_cafe", params={"horizon_days": 0})
    assert r.status_code == 422
    r = client.get("/api/forecast/demo_urban_cafe", params={"horizon_days": 200})
    assert r.status_code == 422


@pytest.mark.skipif(not HAS_MODEL, reason="model not trained")
def test_simulate_endpoint():
    r = client.post("/api/simulate", json={
        "store_id": KNOWN_BUSINESS,
        "price_change_pct": 10.0,
        "marketing_spend": 200.0,
        "horizon_days": 14,
    })
    assert r.status_code == 200
    body = r.json()
    assert len(body["baseline_forecast"]) == 14
    assert len(body["adjusted_forecast"]) == 14
    for key in ("revenue_change_pct", "profit_change_pct", "volume_change_pct"):
        assert key in body["kpi_deltas"]
    assert body["explanation"]


def test_simulate_unknown_business_404():
    r = client.post("/api/simulate", json={"store_id": UNKNOWN_BUSINESS})
    assert r.status_code == 404


def test_simulate_price_validation():
    r = client.post("/api/simulate", json={"store_id": KNOWN_BUSINESS, "price_change_pct": 500.0})
    assert r.status_code == 422


@pytest.mark.skipif(not HAS_MODEL, reason="model not trained")
def test_optimize_single_lever():
    r = client.post("/api/optimize", json={
        "store_id": KNOWN_BUSINESS, "mode": "single_lever", "lever": "price",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "single_lever"
    assert body["optimal_value"] is not None
    assert body["optimal_profit"] is not None
    assert len(body["profit_curve"]) > 0


def test_optimize_single_lever_requires_lever():
    r = client.post("/api/optimize", json={"store_id": KNOWN_BUSINESS, "mode": "single_lever"})
    assert r.status_code == 400


def test_optimize_budget_requires_total():
    r = client.post("/api/optimize", json={"store_id": KNOWN_BUSINESS, "mode": "budget_allocation"})
    assert r.status_code == 400


@pytest.mark.skipif(not HAS_MODEL, reason="model not trained")
def test_optimize_budget_allocation():
    r = client.post("/api/optimize", json={
        "store_id": KNOWN_BUSINESS, "mode": "budget_allocation", "total_budget": 1000.0,
    })
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body["allocations"], dict)
    assert sum(body["allocations"].values()) == pytest.approx(1000.0, rel=1e-6)


@pytest.mark.skipif(not HAS_MODEL, reason="model not trained")
def test_optimize_budget_shares_and_solver():
    r = client.post("/api/optimize", json={
        "store_id": KNOWN_BUSINESS, "mode": "budget_allocation",
        "total_budget": 9000.0, "max_share": 0.6,
    })
    assert r.status_code == 200
    body = r.json()
    assert all(v <= 5400.0 + 0.01 for v in body["allocations"].values())
    assert sum(body["allocations"].values()) == pytest.approx(9000.0, rel=1e-6)
    assert body["detail"]["solver"] in ("pulp_cbc", "heuristic")
    assert "status" in body["detail"]


def test_optimize_budget_infeasible_shares():
    r = client.post("/api/optimize", json={
        "store_id": KNOWN_BUSINESS, "mode": "budget_allocation",
        "total_budget": 5000.0, "min_share": 0.5,
    })
    assert r.status_code == 400


def test_optimize_budget_share_range_validation():
    r = client.post("/api/optimize", json={
        "store_id": KNOWN_BUSINESS, "mode": "budget_allocation",
        "total_budget": 5000.0, "max_share": 1.5,
    })
    assert r.status_code == 422


def test_query_empty_rejected():
    r = client.post("/api/query", json={"query": "   ", "store_id": KNOWN_BUSINESS})
    assert r.status_code == 400