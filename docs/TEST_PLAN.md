# Test Plan

## 1. Overview

Testing is organized into four layers: **unit tests**, **integration tests**, **end‑to‑end tests**, and **synthetic ground‑truth validation**. All automated tests use `pytest` (backend) and `jest` / React Testing Library (frontend).

## 2. Test Strategy Summary

| Layer | Scope | Tool | Execution |
|-------|-------|------|-----------|
| Unit | Individual functions and classes | pytest | On every commit (CI) |
| Integration | API endpoint → module interactions | pytest + httpx | On every PR |
| End‑to‑End | Full user flow (UI → API → response) | Playwright or Cypress | Pre‑release |
| Validation | Simulator accuracy vs synthetic ground truth | pytest | On every simulator change |

## 3. Unit Tests

### 3.1 Data Pipeline (`tests/test_data_pipeline.py`)

| Test | Description | Assertion |
|------|-------------|-----------|
| `test_conform_adds_missing_columns` | `_conform()` fills missing columns with NaN | All 10 unified columns present |
| `test_conform_drops_extra_columns` | Extra columns are removed | Only 10 columns remain |
| `test_generate_synthetic_row_count` | Correct number of rows generated | `num_days × num_stores` |
| `test_generate_synthetic_reproducible` | Same seed → same output | Two runs with seed=42 are identical |
| `test_generate_synthetic_columns` | Output has unified schema | All 10 columns present |
| `test_generate_synthetic_value_ranges` | Sales ≥ 0, staff ≥ 0, price > 0 | No negative values |

### 3.2 Forecasting Engine (`tests/test_forecasting.py`)

| Test | Description | Assertion |
|------|-------------|-----------|
| `test_feature_engineering_lags` | Lag features computed correctly | `lag_7[i] == sales[i-7]` |
| `test_feature_engineering_rolling` | Rolling mean computed correctly | Manual calculation match |
| `test_lightgbm_trains_without_error` | Model trains on sample data | No exceptions |
| `test_lightgbm_output_shape` | Forecast returns correct number of points | `len(output) == horizon_days` |
| `test_prophet_output_shape` | Prophet returns correct horizon | Same as above |
| `test_forecast_confidence_bounds` | `lower_bound < predicted < upper_bound` | For all forecast points |

### 3.3 Simulator (`tests/test_simulator.py`)

| Test | Description | Assertion |
|------|-------------|-----------|
| `test_price_elasticity_unit_elastic` | ε=−1.0, price +10% → revenue unchanged | Revenue delta ≈ 0% |
| `test_price_elasticity_elastic` | ε=−1.5, price +10% → revenue decreases | Revenue delta < 0 |
| `test_price_elasticity_inelastic` | ε=−0.5, price +10% → revenue increases | Revenue delta > 0 |
| `test_marketing_zero_spend` | spend=0 → no lift | lift = 0 |
| `test_marketing_diminishing_returns` | Doubling spend < doubles lift | lift(2x) < 2 × lift(1x) |
| `test_staffing_adequate` | staff ≥ demand → effect = 1.0 | No penalty |
| `test_staffing_understaffed` | staff < demand → effect < 1.0 | Sales capped |
| `test_combined_levers_multiplicative` | All three levers → product of effects | price × marketing × staffing |
| `test_negative_price_rejected` | price ≤ 0 → error | ValueError raised |
| `test_explanation_generated` | Result contains non‑empty explanation | `len(explanation) > 0` |

### 3.4 Optimization Engine (`tests/test_optimization.py`)

| Test | Description | Assertion |
|------|-------------|-----------|
| `test_single_lever_finds_peak` | Grid search on known parabolic profit curve | Within 2% of analytical max |
| `test_multi_lever_converges` | SciPy minimizer converges | `result.success == True` |
| `test_budget_allocation_sums_to_budget` | Allocations sum ≤ total budget | `sum(alloc) <= budget` |
| `test_budget_allocation_non_negative` | All allocations ≥ 0 | No negative values |
| `test_optimizer_with_zero_budget` | Zero marketing → returns baseline | profit ≈ baseline profit |
| `test_optimize_budget_max_share_cap` | No channel exceeds max_share | Each alloc ≤ cap, sum exact |
| `test_optimize_budget_min_share_floor` | Every channel gets min_share | Each alloc ≥ floor, sum exact |
| `test_optimize_budget_infeasible_shares` | Infeasible bounds raise | `ValueError` |
| `test_optimize_budget_piecewise_spreads` | Diminishing returns spread spend | Winner does not take all, solver Optimal |
| `test_optimize_budget_heuristic_fallback` | Blocked pulp → heuristic | `solver == "heuristic"`, sum exact |
| `test_query_endpoint_budget_dispatch` | Budget phrasing → budget_allocation | `result.mode == "budget_allocation"` |

### 3.5 NL Interface (`tests/test_nl_interface.py`)

| Test | Description | Assertion |
|------|-------------|-----------|
| `test_parse_price_query` | "Raise prices 10%" → simulate action | `action == "simulate"`, `price_change_pct == 10` |
| `test_parse_forecast_query` | "Show me the forecast" → forecast action | `action == "forecast"` |
| `test_parse_optimize_query` | "Best price?" → optimize action | `action == "optimize"`, `lever == "price"` |
| `test_parse_ambiguous_query` | "Should I change something?" → clarify | `action == "clarify"` |
| `test_parse_out_of_scope` | "What's the weather?" → clarify | `action == "clarify"` |

> **Note**: NL tests require a live LLM API or a mocked response. Use `unittest.mock.patch` to mock the Gemini API for CI.

## 4. Integration Tests (`tests/test_api.py`)

| Test | Description | Assertion |
|------|-------------|-----------|
| `test_health_endpoint` | `GET /api/health` returns 200 | `status == "ok"` |
| `test_list_businesses` | `GET /api/businesses` returns demo businesses | Length ≥ 2 |
| `test_get_forecast` | `GET /api/forecast/demo_urban_cafe` returns forecast | Array of ForecastPoints |
| `test_simulate_endpoint` | `POST /api/simulate` with price change | Returns kpi_deltas |
| `test_optimize_endpoint` | `POST /api/optimize` single lever | Returns optimal_value |
| `test_nl_query_endpoint` | `POST /api/query` with NL text | Returns parsed_action + result |
| `test_invalid_store_404` | `GET /api/forecast/nonexistent` | Returns 404 |
| `test_invalid_simulate_400` | `POST /api/simulate` with bad params | Returns 400 |

### Running Integration Tests

```bash
# Start the backend first
uvicorn app.main:app --port 8000 &

# Run integration tests
pytest tests/test_api.py -v --base-url http://localhost:8000
```

## 5. End‑to‑End Tests

### 5.1 Test Scenarios (Playwright)

| Scenario | Steps | Expected |
|----------|-------|----------|
| Business selection | Load `/` → Click "Urban Café" | Navigate to `/dashboard?business=demo_urban_cafe` |
| View baseline forecast | Land on dashboard | Forecast chart renders with ≥ 30 data points |
| Slider simulation | Move price slider to +10% → Click "Run Simulation" | KPI cards update, adjusted line appears on chart |
| Chat query | Type "What if I raise prices 10%" → Click Send | Chat response appears with explanation |
| Optimization | Click "Optimize Price" button | Profit curve chart appears with optimal marker |

### 5.2 Running E2E Tests

```bash
cd frontend/
npx playwright test
```

## 6. Synthetic Ground‑Truth Validation

This is the **most important validation** for the project. It proves the simulator isn't just an LLM guessing.

### 6.1 Methodology

1. Generate synthetic data with **known** parameters:
   - `elasticity = −1.2`
   - `max_lift = 0.30`, `k = 0.0005`
   - `staff_productivity = 50`

2. Feed the simulator a price change and compare output to the analytical formula:
   ```
   expected_volume = baseline × (1.10)^(−1.2) = baseline × 0.886
   actual_volume = simulator output
   error = |actual − expected| / expected
   ```

3. **Pass criterion**: Error < 5% for all single‑lever tests, < 10% for combined.

### 6.2 Validation Test File

```python
# tests/test_validation.py

@pytest.mark.parametrize("price_change,elasticity,expected_volume_ratio", [
    (10,  -1.2, 1.10 ** -1.2),
    (-10, -1.2, 0.90 ** -1.2),
    (20,  -0.8, 1.20 ** -0.8),
    (5,   -1.5, 1.05 ** -1.5),
    (0,   -1.2, 1.0),  # no change
])
def test_price_impact_against_ground_truth(price_change, elasticity, expected_volume_ratio):
    config = {"price_elasticity": elasticity, "base_price": 10.0}
    baseline = [{"date": "2024-01-01", "predicted_sales": 1000}]
    result = simulate(baseline, price_change_pct=price_change, business_config=config)
    actual_ratio = result["lever_effects"]["price_effect"]
    assert abs(actual_ratio - expected_volume_ratio) / expected_volume_ratio < 0.05
```

## 7. Performance Benchmarks

| Operation | Target | Measurement |
|-----------|--------|------------|
| Forecast inference (30 days) | < 500 ms | `time.perf_counter()` |
| Simulation (single lever) | < 100 ms | `time.perf_counter()` |
| Optimization (single sweep, 50 steps) | < 1 s | `time.perf_counter()` |
| NL query parsing | < 1 s | Gemini API latency |
| End‑to‑end (NL → result) | < 3 s | Frontend timer |

## 8. Running All Tests

```bash
# Backend unit + integration
pytest tests/ -v --cov=app --cov-report=html

# Frontend
cd frontend/
npm test

# E2E
cd frontend/
npx playwright test

# Validation
pytest tests/test_validation.py -v
```

## 9. CI Configuration

Tests run automatically on every push via GitHub Actions (see `DEPLOYMENT_GUIDE.md` § CI/CD Pipeline).
