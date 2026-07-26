# Team Roles & Responsibilities

## 1. Overview

The team consists of **4 members**, each owning a distinct module with clear deliverables. Modules are intentionally decoupled so they can be developed and reviewed independently.

## 2. Role Definitions

---

### Role 1: Data & Forecasting Engineer

**Primary responsibility**: Turn raw datasets into a trained, validated forecasting model.

| Deliverable | Phase | Documents to Read |
|-------------|-------|-------------------|
| Dataset download, extraction, and cleaning | Phase 1 (Weeks 2–4) | `DATA_STRATEGY.md` |
| Exploratory data analysis (EDA) notebook | Phase 1 | `DATA_STRATEGY.md` |
| Feature engineering pipeline | Phase 1 | `FORECASTING_SPEC.md` |
| LightGBM model training + hyper‑parameter tuning | Phase 1 | `FORECASTING_SPEC.md` |
| Prophet model training | Phase 1 | `FORECASTING_SPEC.md` |
| Backtesting and evaluation (MAPE, RMSE vs. naïve) | Phase 1 | `FORECASTING_SPEC.md`, `TEST_PLAN.md` |
| Model persistence (`.joblib` / `.pkl`) | Phase 1 | `FORECASTING_SPEC.md` |
| SHAP explainability (stretch goal) | Phase 5 | `FORECASTING_SPEC.md` § Explainability |

**Key interfaces**:
- Provides trained model artifacts consumed by the Backend engineer.
- Provides `final_dataset.csv` used by the Simulation engineer for synthetic validation.

**Common documents**: `PROJECT_CHARTER.md`, `ARCHITECTURE.md`, `CONTRIBUTING.md`, `AGENT_PROTOCOL.md`

---

### Role 2: Simulation & Optimization Engineer

**Primary responsibility**: Build the decision‑impact simulator and optimization engine.

| Deliverable | Phase | Documents to Read |
|-------------|-------|-------------------|
| Synthetic data generator (tunable parameters) | Phase 2 (Weeks 5–7) | `DATA_STRATEGY.md` § Synthetic |
| Price elasticity curve implementation | Phase 2 | `SIMULATOR_SPEC.md` |
| Marketing response curve implementation | Phase 2 | `SIMULATOR_SPEC.md` |
| Staffing productivity curve implementation | Phase 2 | `SIMULATOR_SPEC.md` |
| Combined multi‑lever simulation | Phase 2 | `SIMULATOR_SPEC.md` |
| Validation against synthetic ground truth | Phase 2 | `SIMULATOR_SPEC.md`, `TEST_PLAN.md` |
| Single‑lever optimizer (grid search) | Phase 3 (Weeks 8–9) | `OPTIMIZATION_SPEC.md` |
| Multi‑lever optimizer (SciPy) | Phase 3 | `OPTIMIZATION_SPEC.md` |
| Budget allocation optimizer (PuLP) | Phase 3 | `OPTIMIZATION_SPEC.md` |
| Optimizer validation vs. analytical optimum | Phase 3 | `OPTIMIZATION_SPEC.md`, `TEST_PLAN.md` |

**Key interfaces**:
- Exposes `simulate()` and `optimize()` functions consumed by the Backend engineer.
- Consumes baseline forecast from the Forecasting engineer.

**Common documents**: `PROJECT_CHARTER.md`, `ARCHITECTURE.md`, `CONTRIBUTING.md`, `AGENT_PROTOCOL.md`

---

### Role 3: Backend & LLM Orchestration Engineer (Integration Lead)

**Primary responsibility**: Build the FastAPI service, wire all modules together, and implement the NL interface.

| Deliverable | Phase | Documents to Read |
|-------------|-------|-------------------|
| FastAPI project scaffold | Phase 3 (Weeks 8–9) | `ARCHITECTURE.md`, `API_SPEC.yaml` |
| `/api/businesses` endpoint | Phase 3 | `API_SPEC.yaml` |
| `/api/forecast/{store_id}` endpoint | Phase 3 | `API_SPEC.yaml`, `FORECASTING_SPEC.md` |
| `/api/simulate` endpoint | Phase 3 | `API_SPEC.yaml`, `SIMULATOR_SPEC.md` |
| `/api/optimize` endpoint | Phase 3 | `API_SPEC.yaml`, `OPTIMIZATION_SPEC.md` |
| NL intent parser (Gemini function‑calling) | Phase 3 | `NL_INTERFACE.md` |
| `/api/query` endpoint (NL end‑to‑end) | Phase 3 | `NL_INTERFACE.md`, `API_SPEC.yaml` |
| Error handling, logging, CORS configuration | Phase 3 | `DEPLOYMENT_GUIDE.md` |
| Database setup and seeding scripts | Phase 3 | `DATA_STRATEGY.md` § Database Schema |
| Integration testing | Phase 4 | `TEST_PLAN.md` |
| Overall architecture oversight | All phases | `ARCHITECTURE.md` |

**Key interfaces**:
- Consumes model artifacts from Forecasting engineer.
- Consumes `simulate()` and `optimize()` from Simulation engineer.
- Provides REST API consumed by the Frontend engineer.

**Common documents**: `PROJECT_CHARTER.md`, `ARCHITECTURE.md`, `CONTRIBUTING.md`, `AGENT_PROTOCOL.md`, `CONTEXT_LEDGER.json`

---

### Role 4: Frontend & Product Engineer

**Primary responsibility**: Build the dashboard UI, chat interface, and demo presentation.

| Deliverable | Phase | Documents to Read |
|-------------|-------|-------------------|
| Next.js project scaffold + design system | Phase 4 (Weeks 10–11) | `UI_MOCKUPS.md` |
| Business selector landing page | Phase 4 | `UI_MOCKUPS.md` |
| KPI delta cards component | Phase 4 | `UI_MOCKUPS.md` |
| Forecast chart (Recharts/Plotly) | Phase 4 | `UI_MOCKUPS.md`, `API_SPEC.yaml` |
| Chat interface component | Phase 4 | `UI_MOCKUPS.md`, `NL_INTERFACE.md` |
| Lever sliders + simulation trigger | Phase 4 | `UI_MOCKUPS.md`, `API_SPEC.yaml` |
| Explanation panel | Phase 4 | `UI_MOCKUPS.md` |
| Optimization profit curve chart | Phase 4 | `UI_MOCKUPS.md`, `OPTIMIZATION_SPEC.md` |
| Responsive design + animations | Phase 4 | `UI_MOCKUPS.md` |
| Demo narrative and presentation slides | Phase 5 (Weeks 12–13) | `EVALUATION_DEMO.md` |

**Key interfaces**:
- Consumes REST API provided by the Backend engineer.
- Collaborates with Backend engineer on API response shapes.

**Common documents**: `PROJECT_CHARTER.md`, `ARCHITECTURE.md`, `CONTRIBUTING.md`, `AGENT_PROTOCOL.md`

---

## 3. Communication

| Channel | Frequency | Purpose |
|---------|-----------|---------|
| Weekly sync (20 min) | Every Monday | Progress check, blocker discussion |
| Shared checklist | Continuous | `agents/PROGRESS_TRACKING.md` |
| Context ledger | On each decision | `agents/CONTEXT_LEDGER.json` |
| Git PRs | On each feature | Code review and integration |

## 4. Decision Authority

| Decision Type | Authority |
|---------------|-----------|
| Architecture / integration | Role 3 (Backend Lead) |
| Data schema changes | Roles 1 + 3 (Data + Backend) |
| Simulator parameter changes | Role 2 (Simulation) |
| UI/UX design decisions | Role 4 (Frontend) |
| Timeline adjustments | All (consensus at weekly sync) |
| Scope changes | All (requires charter update) |
