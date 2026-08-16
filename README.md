# AI Digital Twin for Small Businesses

> An AI‑powered digital twin that lets small business owners test "what‑if" decisions before committing real resources.

## 🎯 What Is This?

Type a question like *"What if I raise prices 10%?"* and instantly see the projected impact on sales, profit, and customer volume — powered by real retail datasets, transparent economic models, and an optimization engine.

**Target vertical**: Retail / Restaurant  
**Demo**: 3 pre‑loaded businesses with distinct characteristics  
**Approach**: LLM for intent parsing only; all numbers from deterministic math

## 🏗 Architecture

```
User → Chat / Sliders → FastAPI → NL Parser (rule-based, Gemini-ready)
                                   ↓
                         Forecasting Engine (XGBoost)
                                   ↓
                         Decision‑Impact Simulator (transparent math)
                                   ↓
                         Optimization Engine (SciPy / PuLP)
                                   ↓
                         Dashboard (React + Recharts)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full system diagram.

## 🚀 Quick Start

### Prerequisites

- Python ≥ 3.10
- Node.js ≥ 18
- Git

### Backend

```bash
# Clone
git clone https://github.com/your-org/AI-Digital-Twin-For-Small-Business.git
cd AI-Digital-Twin-For-Small-Business

# Python environment
python -m venv venv
source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Optional: add GEMINI_API_KEY to enable the LLM NL path (rule-based parser works without it)

# Run data pipeline (writes final_dataset.csv)
python src/data/data_pipeline.py

# Feature engineering (writes features.csv)
python src/data/feature_engineering.py

# Train the XGBoost model + refresh models/metrics_summary.json
python src/forecasting/forecasting_engine.py

# Start server
uvicorn app.main:app --reload --port 8000
# → http://localhost:8000/docs (interactive OpenAPI UI)
```

### Frontend

```bash
cd frontend/
npm install
cp .env.local.example .env.local
# Edit .env.local with your backend URL (default http://localhost:8000)

npm run dev
# → http://localhost:3000
```

### Database

**Local dev (SQLite):**
```bash
# Set in .env: DATABASE_URL=sqlite:///./dev.db
# Tables auto-created on first run
```

**Production (Supabase free tier):**
```bash
# Set in .env: DATABASE_URL=postgresql://...
python -m alembic upgrade head
python scripts/seed_demo_businesses.py
```

## 📊 Datasets

| Dataset | Source | What It Covers |
|---------|--------|---------------|
| Rossmann Store Sales | Kaggle | Daily sales + promotions |
| Walmart Sales Forecasting | Kaggle | Weekly sales + markdowns |
| UCI Online Retail II | UCI ML Repository | Transaction‑level + prices |
| Synthetic | Self‑generated | All levers (price, marketing, staffing) |

## 🧪 Running Tests

```bash
# Backend unit + integration tests
pytest tests/ -v --cov=src

# Frontend tests
cd frontend/ && npm test

# Synthetic ground-truth validation
pytest tests/test_validation.py -v
```

## 📁 Project Structure & Team Role Mapping

```text
AI-Digital-Twin-For-Small-Business/
├── docs/                             # Full documentation suite
│   ├── ARCHITECTURE.md               # System design & API flow
│   ├── TEAM_ROLES.md                 # Role breakdown for 4 teammates
│   ├── forecasting/
│   │   ├── FORECASTING_SPEC.md       # Forecasting math & specifications
│   │   ├── FEATURE_DICTIONARY.md     # Complete dictionary of all 25 features & business meanings
│   │   └── MODEL_COMPARISON.md       # Empirical benchmarks (XGBoost vs LightGBM)
│   ├── simulator/SIMULATOR_SPEC.md   # Decision-impact math specifications
│   └── optimization/OPTIMIZATION_SPEC.md # SciPy & PuLP solver specifications
├── models/                           # Trained ML model artifacts
│   ├── xgb_model.joblib              # Primary XGBoost forecast model (gitignored; regenerate via src/forecasting)
│   └── metrics_summary.json          # Benchmark evaluation metrics (WMAPE/RMSE/R²)
├── src/                              # Main Python Application Source
│   ├── data/                         # [Role 1: Data & Feature Pipeline]
│   │   ├── data_pipeline.py          # Ingests & aggregates 4 datasets
│   │   └── feature_engineering.py    # Lags, rolling stats, & calendar features
│   ├── forecasting/                  # [Role 1: Forecasting Core]
│   │   └── forecasting_engine.py     # Training, evaluation & inference API
│   ├── simulator/                    # [Role 2: Simulation & Digital Twin Math]
│   │   └── simulator.py              # Elasticity, marketing lift & staffing math
│   └── optimization/                 # [Role 2 & 3: Optimization Solver]
│       └── optimizer.py              # Single-lever, multi-lever & budget allocation
├── app/                              # [Role 3: FastAPI Backend]
│   ├── main.py                       # App entry, CORS, /api/health
│   ├── schemas.py                    # Pydantic models (mirror docs/API_SPEC.yaml)
│   ├── services.py                   # Orchestrates forecast/simulate/optimize
│   ├── nl_parser.py                  # Rule-based NL intent parser (Gemini-ready)
│   └── routers/                      # businesses, forecast, simulate, optimize, query
├── tests/                            # Unit & Integration Test Suite
│   ├── test_forecasting.py           # Feature engineering, metrics, split & forecast API
│   ├── test_simulator.py             # Ground-truth simulation math tests
│   ├── test_calibrator.py            # Elasticity/marketing calibration recovery & fallback
│   ├── test_optimizer.py             # SciPy convergence & grid sweeps
│   ├── test_api.py                   # FastAPI endpoint integration tests
│   ├── test_nl_interface.py          # NL parser + /api/query mapping tests
│   └── test_end_to_end_demo.py       # NL → forecast → simulate pipeline demo
├── frontend/                         # [Role 3 & 4: React Dashboard] Next.js 16 + Tailwind v4 + Recharts
│   ├── app/page.tsx                  # Single-page dashboard orchestrator
│   ├── app/layout.tsx                # Root layout + metadata
│   ├── components/                   # TopBar, KpiCards, ForecastChart, LeverPanel, ChatPanel, OptimizePanel
│   └── lib/                          # api.ts (typed client) + types.ts + format.ts
├── requirements.txt                  # Python dependencies
└── README.md                         # ← You are here
```

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React / Next.js + Recharts |
| Backend | FastAPI (Python) |
| Forecasting | XGBoost (primary), LightGBM/Prophet benchmarks |
| Simulation | Python (NumPy / pandas) |
| Optimization | SciPy / PuLP |
| NL Interface | Rule-based parser + optional Gemini LLM path (auto-fallback) |
| Database | Postgres (Supabase free) / SQLite |
| Deploy | Vercel (frontend) + Render (backend) |

## 📖 Documentation

All detailed documentation is in the `docs/` directory. Start with:

1. [Project Charter](docs/PROJECT_CHARTER.md) — goals, scope, constraints
2. [Architecture](docs/ARCHITECTURE.md) — system design
3. [Team Roles](docs/TEAM_ROLES.md) — who does what
4. [Contributing](CONTRIBUTING.md) — how to contribute

## 📌 License

MIT License — see [LICENSE.md](LICENSE.md).  
This project is for academic and demonstration purposes.
