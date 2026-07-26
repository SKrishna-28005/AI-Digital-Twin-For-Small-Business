# Architecture Overview

## 1. High‑Level System Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                              │
│   ┌──────────────┐    ┌──────────────────────────────────────────┐  │
│   │  Chat Box     │    │  KPI Dashboard  (Recharts / Plotly)     │  │
│   │  (NL query)   │    │  • Forecast chart  • KPI delta cards    │  │
│   └──────┬───────┘    │  • Scenario comparison  • Explanations  │  │
│          │             └──────────────────┬───────────────────────┘  │
│          │                                │                          │
│   React / Next.js  ──── Vercel (free) ────┘                          │
└──────────┼────────────────────────────────┼──────────────────────────┘
           │  POST /api/query               │  GET /api/forecast
           ▼                                ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      API ORCHESTRATOR (FastAPI)                       │
│                      Render / Railway (free tier)                     │
│                                                                      │
│  ┌────────────────┐   ┌──────────────┐   ┌───────────────────────┐  │
│  │ NL Intent      │   │ Forecasting  │   │ Decision‑Impact       │  │
│  │ Parser (LLM    │──▶│ Engine       │──▶│ Simulator             │  │
│  │ function‑call) │   │ (LightGBM +  │   │ (price / marketing /  │  │
│  └────────────────┘   │  Prophet)    │   │  staffing curves)     │  │
│                        └──────┬───────┘   └──────────┬────────────┘  │
│                               │                      │               │
│                               ▼                      ▼               │
│                        ┌──────────────────────────────────┐          │
│                        │   Optimization Engine            │          │
│                        │   (SciPy / PuLP)                 │          │
│                        └──────────────┬───────────────────┘          │
│                                       │                              │
│                                       ▼                              │
│                        ┌──────────────────────────────────┐          │
│                        │   Data Store                     │          │
│                        │   Postgres (Supabase free) or    │          │
│                        │   SQLite (local dev)             │          │
│                        └──────────────────────────────────┘          │
└──────────────────────────────────────────────────────────────────────┘
```

## 2. Request Flow

1. **User submits query** via chat box or adjusts sliders on the dashboard.
2. **Frontend** sends a `POST /api/query` to the FastAPI backend.
3. **NL Intent Parser** calls the LLM (Gemini/Claude) in **function‑calling mode** to convert free text into a structured object:
   ```json
   { "lever": "price", "change_pct": 10, "store_id": "demo_01" }
   ```
   The LLM **never** computes numbers — it only extracts intent.
4. **Forecasting Engine** generates a baseline forecast (trend + seasonality) for the requested store and horizon.
5. **Decision‑Impact Simulator** adjusts the baseline using the parsed lever(s) and transparent mathematical formulas.
6. **Optimization Engine** (if requested) searches for the best lever setting to maximize profit.
7. **API returns** the response:
   ```json
   {
     "baseline_forecast": [...],
     "adjusted_forecast": [...],
     "kpi_deltas": { "revenue": "+8.2%", "profit": "+5.1%", "volume": "-2.9%" },
     "explanation": "Raising prices by 10% increases revenue but reduces volume due to price elasticity of -1.2.",
     "optimal_suggestion": { "price_change_pct": 7.5, "expected_profit_gain": "+6.3%" }
   }
   ```
8. **Dashboard** renders before/after charts, KPI delta cards, and the plain‑English explanation.

## 3. Component Details

### 3.1 Frontend (React / Next.js)
- **Tech**: React 18+ or Next.js 14+ with App Router.
- **Charting**: Recharts (lightweight) or Plotly (interactive).
- **State management**: React Context or Zustand (lightweight).
- **Pages**:
  - `/` — Landing / business selector.
  - `/dashboard` — Main KPI dashboard + chat interface.
- **Deployment**: Vercel free tier.

### 3.2 API Orchestrator (FastAPI)
- **Framework**: FastAPI 0.100+.
- **Responsibilities**:
  - Receive user queries (NL or structured).
  - Dispatch to NL parser, forecasting engine, simulator, optimizer.
  - Aggregate results and return JSON response.
- **Key endpoints** (see `API_SPEC.yaml` for full detail):
  - `POST /api/query` — Main NL query endpoint.
  - `GET /api/forecast/{store_id}` — Baseline forecast.
  - `POST /api/simulate` — Run simulation with explicit parameters.
  - `POST /api/optimize` — Get optimization recommendation.
  - `GET /api/businesses` — List demo businesses.
- **Deployment**: Render or Railway free tier.

### 3.3 NL Intent Parser
- **LLM**: Gemini API (free tier) or Claude API, used in **structured output / function‑calling** mode.
- **Input**: Free‑text user query.
- **Output**: Structured JSON matching a fixed schema of supported levers.
- **Guardrails**: Reject or ask for clarification on out‑of‑schema queries. The LLM never computes numerical results.

### 3.4 Forecasting Engine
- **Models**: LightGBM (primary), Prophet (interpretable comparison).
- **Features**: Lag features, rolling averages, day‑of‑week, month, holiday flags, promotion indicators.
- **Training data**: Unified dataset from data pipeline (`data_pipeline.py`).
- **Output**: Array of `{ date, predicted_sales, lower_bound, upper_bound }`.

### 3.5 Decision‑Impact Simulator
- **Price lever**: `volume_new = volume_base × (price_new / price_base) ^ elasticity`
- **Marketing lever**: `lift = max_lift × (1 − e^(−k × spend))`
- **Staffing lever**: Productivity curve capping throughput per employee, queueing penalty when understaffed.
- **Combined**: `adjusted = baseline × price_effect × marketing_effect × staffing_effect`
- **Parameters**: Literature‑sourced defaults, configurable per demo business.

### 3.6 Optimization Engine
- **Single‑lever**: Grid search over the lever range.
- **Multi‑lever continuous**: `scipy.optimize.minimize` with bounds.
- **Budget allocation**: PuLP linear program for channel‑split problems.
- **Objective**: Maximize `profit = revenue − costs`.

### 3.7 Data Store
- **Production/demo**: Postgres via Supabase (free tier, 500 MB).
- **Local dev**: SQLite file.
- **Schema**: Business configs, historical data, synthetic data, forecast cache.

## 4. Technology Stack Summary

| Layer | Technology | Justification |
|-------|-----------|---------------|
| Frontend | React / Next.js | Standard, fast to build, good demo polish |
| Charting | Recharts / Plotly | Lightweight, interactive |
| Backend | FastAPI | Async, fast, Python ML ecosystem |
| Forecasting | LightGBM + Prophet | Fast, interpretable, strong baselines |
| Simulation | Python (NumPy / pandas) | Transparent math, easy to unit‑test |
| Optimization | SciPy / PuLP | No need for heavier solvers at this scale |
| NL Interface | Gemini / Claude API | Cheap, fast, function‑calling mode |
| Database | Postgres (Supabase) / SQLite | Free tier, standard SQL |
| Frontend deploy | Vercel | Free tier, CDN, zero‑config |
| Backend deploy | Render / Railway | Free tier, Docker support |

## 5. Data Flow Diagram

```
Public Datasets (Kaggle, UCI)
        │
        ▼
  data_pipeline.py  ──▶  Unified CSV (final_dataset.csv)
        │                         │
        ▼                         ▼
  Synthetic Generator       Database (Postgres / SQLite)
  (configurable params)          │
                                 ▼
                         Forecasting Engine
                                 │
                                 ▼
                         Decision‑Impact Simulator
                                 │
                                 ▼
                         Optimization Engine
                                 │
                                 ▼
                           API Response
                                 │
                                 ▼
                           Frontend Dashboard
```

## 6. Security & Configuration

- **API keys**: Stored in environment variables (`.env`), never committed.
- **CORS**: Restricted to frontend origin in production.
- **No real auth**: Demo businesses are pre‑loaded; no user registration.
- **Rate limiting**: Optional (Render free tier has natural limits).
