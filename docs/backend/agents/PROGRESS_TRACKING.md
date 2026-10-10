# Progress Tracking

> Last updated: 2026‑08‑16

## Phase 0 — Framing (Week 1)

- [x] Vertical chosen: Retail / Restaurant
- [x] Datasets identified: Rossmann, Walmart, UCI Online Retail
- [x] Architecture document created
- [x] Role split defined
- [x] Documentation structure established
- [x] Agent protocol defined
- [x] Context ledger initialized

## Phase 1 — Data + Baseline Forecasting (Weeks 2–4)

- [x] Download and extract all raw datasets (Rossmann/Walmart/UCI present locally; pipeline also ships a synthetic generator)
- [x] Run `data_pipeline.py` → generate `final_dataset.csv`
- [ ] Exploratory data analysis (EDA) notebook
- [x] Feature engineering pipeline (lags, rolling, time features) — 25 base + `source` = 26 features
- [x] Train XGBoost baseline model (superseded LightGBM as primary — see decisions #6)
- [ ] Train Prophet baseline model
- [x] Backtest model: compute WMAPE, RMSE, MAE, R² vs. naïve
- [x] Save model artifacts (`.joblib`)
- [x] Document evaluation results in `models/metrics_summary.json`
- [x] Real forecast inference API (`forecast()`: recursive feature rebuild, proportional confidence bands, synthetic-history fallback for demo stores)

## Phase 2 — Decision‑Impact Simulator (Weeks 5–7)

- [x] Implement price elasticity curve (consolidated in `src/simulator/simulator.py`)
- [x] Implement marketing response curve (consolidated in `src/simulator/simulator.py`)
- [x] Implement staffing productivity curve (consolidated in `src/simulator/simulator.py`)
- [x] Implement combined simulator engine (`src/simulator/simulator.py::simulate`)
- [x] Build synthetic data generator with tunable parameters
- [x] Validate simulator against synthetic ground truth
- [x] Write unit tests for all three levers
- [x] Write unit tests for combined multi‑lever simulation
- [x] Define 3 demo business configs (JSON)

## Phase 3 — Optimizer + NL Interface (Weeks 8–9)

- [x] Implement single‑lever optimizer (grid search, 61/50/21 steps, deduplicated staffing)
- [x] Implement multi‑lever optimizer (SciPy L‑BFGS‑B, mixed-integer via outer staffing grid, ftol 1e-8 maxiter 200)
- [x] Implement budget allocation optimizer — PuLP LP with 3-segment piecewise diminishing returns, min/max share constraints, and share-respecting heuristic fallback; `solver`/`status` reported; `pulp` in `requirements.txt` (decision #8)
- [x] Validate optimizer against analytical optimum (2% profit, SPEC 6.1); budget NL dispatch (`/api/query` budget phrasing → `budget_allocation`); frontend budget controls (amount, channels, max-share) + solver badge
- [x] Set up FastAPI project scaffold (`app/`)
- [x] Implement `/api/health` endpoint
- [x] Implement `/api/businesses` endpoint
- [x] Implement `/api/forecast/{store_id}` endpoint
- [x] Implement `/api/simulate` endpoint
- [x] Implement `/api/optimize` endpoint
- [x] Implement NL intent parser — rule-based (`parse_intent`) + optional Gemini LLM path (`parse_intent_with_llm`, auto-fallback) — `app/nl_parser.py`
- [x] Implement `/api/query` endpoint
- [x] Add CORS, error handling, logging
- [x] Write integration tests for all endpoints (`tests/test_api.py`)
- [x] Write NL interface tests (`tests/test_nl_interface.py`)
- [ ] Set up database and seeding scripts

## Phase 4 — Frontend + Integration (Weeks 10–11)

- [x] Initialize Next.js project with design system (`frontend/`, Next 16 + Tailwind v4 + Recharts)
- [x] Build business selector landing page (`components/TopBar.tsx`)
- [x] Build KPI delta cards component (`components/KpiCards.tsx`)
- [x] Build forecast chart (`components/ForecastChart.tsx` — Recharts bands + decision overlay)
- [x] Build chat interface component (`components/ChatPanel.tsx` — NL queries + quick prompts)
- [x] Build lever sliders + simulation trigger (`components/LeverPanel.tsx`)
- [x] Build explanation panel (assistant messages + explanation text under optimize/simulate)
- [x] Build optimization profit curve chart (`components/OptimizePanel.tsx`)
- [x] Implement responsive design (CSS grid: collapsible chat column on mobile)
- [~] Add animations and micro‑interactions — basic hover/transition states present; polish pending
- [x] End‑to‑end integration testing (backend + `next start` smoke: health, businesses, forecast, query)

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
| 6 | **XGBoost primary model** (supersedes #3; per‑store split + `source` feature, RMSE 1,820.85 / WMAPE 6.61% / R² 0.9969) | 2026‑08‑11 (superseded 2026‑08‑16) |
| 7 | **WMAPE adopted as primary accuracy metric** (raw MAPE is unstable on mixed‑scale sales) | 2026‑08‑16 |
| 8 | **Per‑(source, store) chronological split** replaces the single global date split (prevents cross‑scale/leakage) | 2026‑08‑16 |
| 9 | **Demo business configs recalibrated to daily SMB economics** — old cost params (~$3k/day marketing, 18 staff) exceeded forecast sales scale (~$900/day), producing absurd negative baseline profits | 2026‑08‑16 |
| 10 | **FastAPI backend with rule‑based NL parser** — shipped `app/` (schemas, services, routers, main) + `app/nl_parser.py`; parser is deterministic/offline now, with a Gemini hook kept as an option (decision #4); Pydantic schemas mirror `docs/API_SPEC.yaml` | 2026‑08‑16 |
| 11 | **Next.js frontend shipped against the real API** — `frontend/` (Next 16 + Tailwind v4 + Recharts): business selector, forecast chart w/ confidence band, KPI delta cards, lever sliders → /api/simulate, NL chat → /api/query (simulate/optimize/forecast), optimizer panel → /api/optimize (single/multi/budget). Verified end-to-end over HTTP with the live backend | 2026‑08‑16 |
| 12 | **Gemini LLM path implemented with deterministic fallback** — `parse_intent_with_llm` in `app/nl_parser.py` uses gemini-2.5-flash (free tier) via `google-genai` when `GEMINI_API_KEY` is set; on any failure (no key/package, network, bad JSON) it falls back to the rule-based parser, so `/api/query` never breaks. LLM only extracts intent; numbers stay deterministic (decision #4) | 2026‑08‑16 |
| 13 | **Optimization engine finished & optimized** — `pulp` LP for budget allocation (channel efficiency-weighted, piecewise lift, heuristic fallback), mixed-integer multi-lever (outer staffing grid + inner L-BFGS-B ftol 1e-8 maxiter 200), deduplicated staffing grid, analytical 2% validation; meets SPEC §7 <1s/<3s/<0.5s | 2026‑08‑16 |
| 14 | **Marketing allocation completed end-to-end** — min/max share constraints with infeasible-request errors, genuine 3-segment piecewise diminishing-returns LP objective, solver/status transparency, `/api/query` budget dispatch, frontend budget controls (amount/channels/max-share) + solver badge + lever-aware chart axis | 2026‑10‑10 |
