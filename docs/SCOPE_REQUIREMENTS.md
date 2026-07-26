# Scope & Requirements

## 1. Functional Requirements

### FR‑01: Natural‑Language Query Interface
- User types a free‑text question (e.g., *"What happens if I increase marketing spend by 20 %?"*).
- System parses intent into a structured object: `{ lever: "marketing", change_pct: 20 }`.
- Unsupported queries are rejected with a helpful clarification prompt.

### FR‑02: Baseline Sales Forecasting
- System forecasts daily/weekly sales for a selected store using historical data.
- Two models available: LightGBM (primary) and Prophet (comparison baseline).
- Forecast horizon: 30 days (configurable up to 90).

### FR‑03: Decision‑Impact Simulation
- Given a lever change (price, marketing, staffing), system adjusts the baseline forecast using transparent mathematical models.
- Three levers supported:
  - **Price**: constant‑elasticity demand curve.
  - **Marketing spend**: saturating (diminishing‑returns) response curve.
  - **Staffing**: productivity curve with queueing‑style penalty.
- Combined multi‑lever scenarios supported (all three at once).

### FR‑04: Optimization Engine
- System recommends the optimal lever setting to maximize profit.
- Single‑lever sweep (grid search) and multi‑lever optimization (SciPy bounded minimize).
- Budget‑allocation mode (PuLP LP) for splitting marketing across channels.

### FR‑05: Results Dashboard
- Before/after forecast charts (line chart with confidence band).
- KPI delta cards: revenue, profit, margin, customer volume.
- Plain‑English explanation of *why* the number moved.
- Side‑by‑side scenario comparison (stretch goal).

### FR‑06: Demo Business Selector
- 2–3 pre‑loaded demo businesses (e.g., "Urban Café", "Suburban Retail Store", "Online D2C Brand").
- Each has distinct baseline parameters, region, and historical data.

---

## 2. Non‑Functional Requirements

### NFR‑01: Performance
- End‑to‑end query → chart update: < 3 seconds on average.
- Forecasting inference: < 500 ms per store.

### NFR‑02: Cost
- All services on free‑tier: Vercel (frontend), Render/Railway (backend), Supabase free / SQLite (DB), Gemini API free tier (NL parsing).
- No paid infrastructure dependencies.

### NFR‑03: Modularity
- Each component (forecasting, simulator, optimizer, NL parser) is an independent Python module with a well‑defined interface.
- Frontend communicates with backend exclusively via REST API.

### NFR‑04: Reproducibility
- `requirements.txt` / `pyproject.toml` for Python dependencies.
- `package.json` for frontend.
- Seed‑controlled synthetic data generation for deterministic outputs.
- Environment variables documented in `.env.example`.

### NFR‑05: Testing
- Unit tests for each module (pytest).
- Integration test for end‑to‑end API flow.
- Synthetic ground‑truth validation for simulator accuracy.

### NFR‑06: Documentation
- All modules documented in `docs/`.
- API documented via OpenAPI spec (`docs/API_SPEC.yaml`).
- README with quick‑start instructions.

### NFR‑07: Security (Minimal)
- No real authentication (demo only).
- API keys for LLM stored in environment variables, never committed.
- CORS restricted to frontend origin in production.

---

## 3. Data Requirements

| Dataset | Source | Granularity | Key Columns | Lever Coverage |
|---------|--------|------------|-------------|----------------|
| Rossmann Store Sales | Kaggle | Daily per store | Sales, Promo, StateHoliday, StoreType | Promotions |
| Walmart Sales Forecasting | Kaggle | Weekly per store | Weekly_Sales, MarkDown1–5, IsHoliday | Marketing (markdowns) |
| UCI Online Retail II | UCI ML Repository | Transaction‑level | Quantity, Price, InvoiceDate, Country | Price |
| Synthetic | Self‑generated | Daily per store | All unified columns | Price, Marketing, Staffing |

### Unified Schema
All datasets are mapped to a common schema by the data pipeline:

```
date, store_id, sales, price, promo_flag, marketing_spend, staff_count, holiday_flag, region, source
```

---

## 4. User Stories

| ID | As a… | I want to… | So that… |
|----|-------|-----------|----------|
| US‑01 | Business owner | Ask "What if I raise prices 10 %?" | I can see the projected impact on sales and profit |
| US‑02 | Business owner | Compare two scenarios side by side | I can pick the better strategy |
| US‑03 | Business owner | See which factors drive my forecast | I understand *why* the model predicts what it does |
| US‑04 | Business owner | Get an AI‑recommended optimal price | I don't have to guess the best setting |
| US‑05 | Business owner | Switch between demo businesses | I can explore different retail contexts |
| US‑06 | Developer | Run the full system locally | I can develop and test changes |

---

## 5. Acceptance Criteria Summary

| Requirement | Acceptance Criterion |
|-------------|---------------------|
| Forecasting | MAPE ≤ 10 % on validation; beats naïve baseline by ≥ 15 % |
| Simulator | Recovers known synthetic elasticity within 5 % error |
| Optimizer | Finds profit‑maximizing price within 2 % of analytical optimum |
| NL Interface | ≥ 90 % intent‑parsing accuracy on 50‑query test set |
| Dashboard | Query → chart update < 3 s; all KPI cards render correctly |
| Deployment | Frontend + backend accessible on free‑tier URLs |
