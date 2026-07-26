# Agent Protocol

## 1. Overview

This document defines how multiple AI agents collaborate on the AI Digital Twin project. It establishes naming conventions, context preservation rules, file ownership, and hand‑off protocols to ensure consistency and traceability across agent sessions.

## 2. Agent Roles

| Agent ID | Role | Primary Files | Owner |
|----------|------|---------------|-------|
| `agent-data` | Data & Forecasting | `data_pipeline.py`, `src/forecasting/`, `models/` | Data Engineer |
| `agent-sim` | Simulation & Optimization | `src/simulator/`, `src/optimizer/` | Simulation Engineer |
| `agent-backend` | Backend & LLM Orchestration | `app/`, `src/nl_parser/` | Backend Lead |
| `agent-frontend` | Frontend & Product | `frontend/` | Frontend Engineer |
| `agent-ops` | Deployment & Operations | `.github/`, `scripts/`, config files | Ops Engineer |
| `agent-lead` | Integration & Coordination | `docs/`, `agents/`, root files | Project Lead |

## 3. File Naming Conventions

### Source Code
```
src/
├── forecasting/
│   ├── features.py          # Feature engineering
│   ├── lightgbm_model.py    # LightGBM training & inference
│   ├── prophet_model.py     # Prophet training & inference
│   └── evaluate.py          # Evaluation metrics
├── simulator/
│   ├── price.py             # Price elasticity curve
│   ├── marketing.py         # Marketing response curve
│   ├── staffing.py          # Staffing productivity curve
│   ├── engine.py            # Combined simulator
│   └── synthetic.py         # Synthetic data generator
├── optimizer/
│   ├── single_lever.py      # Grid search
│   ├── multi_lever.py       # SciPy optimization
│   └── budget_alloc.py      # PuLP budget allocation
└── nl_parser/
    ├── parser.py             # LLM intent parsing
    └── schema.py             # Supported action schemas
```

### Backend API
```
app/
├── main.py                   # FastAPI app entry point
├── routes/
│   ├── businesses.py         # /api/businesses
│   ├── forecast.py           # /api/forecast
│   ├── simulate.py           # /api/simulate
│   ├── optimize.py           # /api/optimize
│   └── query.py              # /api/query (NL endpoint)
├── models/                   # Pydantic models
│   ├── business.py
│   ├── forecast.py
│   ├── simulate.py
│   └── optimize.py
└── config.py                 # App configuration
```

### Frontend
```
frontend/
├── src/
│   ├── app/
│   │   ├── page.tsx          # Landing / business selector
│   │   └── dashboard/
│   │       └── page.tsx      # Main dashboard
│   ├── components/
│   │   ├── BusinessCard.tsx
│   │   ├── KPIDeltaCard.tsx
│   │   ├── ForecastChart.tsx
│   │   ├── ChatInterface.tsx
│   │   ├── LeverSliders.tsx
│   │   ├── ExplanationPanel.tsx
│   │   └── Navbar.tsx
│   ├── context/
│   │   └── AppContext.tsx
│   └── lib/
│       └── api.ts            # API client
├── public/
└── package.json
```

## 4. Context Preservation Rules

### 4.1 Context Ledger

Every significant decision, data version change, or hand‑off is recorded in `agents/CONTEXT_LEDGER.json`. This is the **single source of truth** for cross‑agent context.

**When to write an entry:**
- A module's API signature changes.
- A dataset is updated or a new dataset is added.
- A model is retrained with new hyper‑parameters.
- A decision is made that affects other modules.
- A task is handed off from one agent to another.
- An error or blocker is discovered.

**Entry format:**
```json
{
    "id": "CL-001",
    "timestamp": "2024-01-15T10:30:00Z",
    "agent": "agent-data",
    "type": "decision",
    "summary": "Chose LightGBM over XGBoost for baseline forecasting",
    "details": "LightGBM trains 3x faster with equivalent MAPE. XGBoost showed no accuracy advantage on Rossmann data.",
    "affects": ["agent-backend"],
    "references": ["docs/forecasting/FORECASTING_SPEC.md"]
}
```

### 4.2 How to Read Context on Session Start

Every agent session should begin with:
```
1. Read agents/CONTEXT_LEDGER.json (latest 10 entries)
2. Read agents/PROGRESS_TRACKING.md (current task status)
3. Read the agent's own primary files (see §2 table)
4. Read any referenced documents from recent ledger entries
```

### 4.3 How to Write Context on Session End

Every agent session should end with:
```
1. Update agents/CONTEXT_LEDGER.json with any decisions or changes made
2. Update agents/PROGRESS_TRACKING.md with completed / in-progress tasks
3. Commit changes with a descriptive message: "[agent-id] description"
```

## 5. Hand‑Off Protocol

When one agent's work is needed by another:

1. **Producer agent** completes their deliverable and adds a ledger entry:
   ```json
   {
       "type": "handoff",
       "summary": "Forecasting model trained and saved",
       "details": "LightGBM model for demo_urban_cafe saved to models/lgb_demo_urban_cafe.joblib. MAPE=8.3%.",
       "affects": ["agent-backend"],
       "action_required": "Integrate model loading in /api/forecast endpoint"
   }
   ```

2. **Consumer agent** reads the ledger entry and references to understand the deliverable.

3. **Consumer agent** records their integration in the ledger:
   ```json
   {
       "type": "integration",
       "summary": "Integrated forecasting model into /api/forecast endpoint",
       "references": ["CL-005"]
   }
   ```

## 6. Git Commit Conventions

```
[agent-id] type: short description

Types:
- feat:   New feature or functionality
- fix:    Bug fix
- data:   Dataset or pipeline change
- model:  Model training or evaluation
- docs:   Documentation update
- test:   Test addition or update
- ops:    Deployment or CI/CD change
- refactor: Code restructuring

Examples:
[agent-data] feat: add rolling window features to forecasting pipeline
[agent-sim] fix: correct marketing lift formula for zero spend edge case
[agent-backend] feat: implement /api/simulate endpoint
[agent-frontend] feat: add KPI delta cards component
```

## 7. Conflict Resolution

| Conflict Type | Resolution |
|--------------|-----------|
| API schema disagreement | Backend Lead (agent‑backend) has final say; update `API_SPEC.yaml` |
| Data schema change | Data Engineer + Backend Lead discuss; update `DATA_STRATEGY.md` |
| Simulator parameter change | Simulation Engineer updates `SIMULATOR_SPEC.md` and notifies all |
| UI design disagreement | Frontend Engineer has final say; update `UI_MOCKUPS.md` |
| Timeline / priority conflict | Discussed at weekly sync; Project Lead decides |

## 8. Quality Gates

Before a module is considered "done", it must pass:

1. ✅ All unit tests pass (`pytest tests/test_<module>.py`)
2. ✅ Code is documented (docstrings, type hints)
3. ✅ Ledger entry recorded
4. ✅ `PROGRESS_TRACKING.md` updated
5. ✅ Peer review by at least one other agent/team member
