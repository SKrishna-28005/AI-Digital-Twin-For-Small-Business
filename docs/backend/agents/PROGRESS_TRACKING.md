# Progress Tracking

> Last updated: 2026‑07‑26

## Phase 0 — Framing (Week 1)

- [x] Vertical chosen: Retail / Restaurant
- [x] Datasets identified: Rossmann, Walmart, UCI Online Retail
- [x] Architecture document created
- [x] Role split defined
- [x] Documentation structure established
- [x] Agent protocol defined
- [x] Context ledger initialized

## Phase 1 — Data + Baseline Forecasting (Weeks 2–4)

- [ ] Download and extract all raw datasets
- [ ] Run `data_pipeline.py` → generate `final_dataset.csv`
- [ ] Exploratory data analysis (EDA) notebook
- [ ] Feature engineering pipeline (lags, rolling, time features)
- [ ] Train LightGBM baseline model
- [ ] Train Prophet baseline model
- [ ] Backtest both models: compute MAPE, RMSE vs. naïve
- [ ] Save model artifacts (`.joblib`, `.pkl`)
- [ ] Document evaluation results in `models/eval_*.json`

## Phase 2 — Decision‑Impact Simulator (Weeks 5–7)

- [ ] Implement price elasticity curve (`src/simulator/price.py`)
- [ ] Implement marketing response curve (`src/simulator/marketing.py`)
- [ ] Implement staffing productivity curve (`src/simulator/staffing.py`)
- [ ] Implement combined simulator engine (`src/simulator/engine.py`)
- [ ] Build synthetic data generator with tunable parameters
- [ ] Validate simulator against synthetic ground truth
- [ ] Write unit tests for all three levers
- [ ] Write unit tests for combined multi‑lever simulation
- [ ] Define 3 demo business configs (JSON)

## Phase 3 — Optimizer + NL Interface (Weeks 8–9)

- [ ] Implement single‑lever optimizer (grid search)
- [ ] Implement multi‑lever optimizer (SciPy)
- [ ] Implement budget allocation optimizer (PuLP)
- [ ] Validate optimizer against analytical optimum
- [ ] Set up FastAPI project scaffold
- [ ] Implement `/api/health` endpoint
- [ ] Implement `/api/businesses` endpoint
- [ ] Implement `/api/forecast/{store_id}` endpoint
- [ ] Implement `/api/simulate` endpoint
- [ ] Implement `/api/optimize` endpoint
- [ ] Implement NL intent parser (Gemini function‑calling)
- [ ] Implement `/api/query` endpoint
- [ ] Add CORS, error handling, logging
- [ ] Write integration tests for all endpoints
- [ ] Set up database and seeding scripts

## Phase 4 — Frontend + Integration (Weeks 10–11)

- [ ] Initialize Next.js project with design system
- [ ] Build business selector landing page
- [ ] Build KPI delta cards component
- [ ] Build forecast chart (Recharts/Plotly)
- [ ] Build chat interface component
- [ ] Build lever sliders + simulation trigger
- [ ] Build explanation panel
- [ ] Build optimization profit curve chart
- [ ] Implement responsive design
- [ ] Add animations and micro‑interactions
- [ ] End‑to‑end integration testing

## Phase 5 — Polish + Evaluation + Writing (Weeks 12–13)

- [ ] Compile evaluation metrics report
- [ ] Write project report / documentation
- [ ] Create presentation slides
- [ ] Rehearse demo script (at least 2 times)
- [ ] Deploy frontend to Vercel
- [ ] Deploy backend to Render
- [ ] Seed production database
- [ ] Final testing on production
- [ ] Buffer for exam period adjustments

---

## Blockers

| Date | Blocker | Owner | Status |
|------|---------|-------|--------|
| — | None currently | — | — |

## Decisions Log (Quick Reference)

| # | Decision | Date |
|---|----------|------|
| 1 | Vertical: Retail/Restaurant | 2026‑07‑26 |
| 2 | Free‑tier only infrastructure | 2026‑07‑26 |
| 3 | LightGBM primary, Prophet secondary | 2026‑07‑26 |
| 4 | LLM for intent parsing only | 2026‑07‑26 |
| 5 | 3 demo businesses, no real auth | 2026‑07‑26 |
