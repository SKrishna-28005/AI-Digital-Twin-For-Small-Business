# AI Digital Twin for Small Businesses

> An AI‑powered digital twin that lets small business owners test "what‑if" decisions before committing real resources.

## 🎯 What Is This?

Type a question like *"What if I raise prices 10%?"* and instantly see the projected impact on sales, profit, and customer volume — powered by real retail datasets, transparent economic models, and an optimization engine.

**Target vertical**: Retail / Restaurant  
**Demo**: 3 pre‑loaded businesses with distinct characteristics  
**Approach**: LLM for intent parsing only; all numbers from deterministic math

## 🏗 Architecture

```
User → Chat / Sliders → FastAPI → NL Parser (Gemini)
                                   ↓
                            Forecasting Engine (LightGBM + Prophet)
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
# Edit .env with your Gemini API key and database URL

# Run data pipeline
python data_pipeline.py

# Start server
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend/
npm install
cp .env.example .env.local
# Edit .env.local with your backend URL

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
pytest tests/ -v --cov=app

# Frontend tests
cd frontend/ && npm test

# Synthetic ground-truth validation
pytest tests/test_validation.py -v
```

## 📁 Project Structure

```
├── AI-Digital-Twin-For-Small-Business/   # Data files + pipeline
│   ├── data_pipeline.py                  # Dataset loading & merging
│   ├── rossmann-store-sales.zip          # Raw dataset
│   ├── walmart_cleaned.csv.zip           # Raw dataset
│   └── online_retail_II.csv.zip          # Raw dataset
├── docs/                                 # All documentation
│   ├── PROJECT_CHARTER.md
│   ├── SCOPE_REQUIREMENTS.md
│   ├── ARCHITECTURE.md
│   ├── DATA_STRATEGY.md
│   ├── TEST_PLAN.md
│   ├── RISK_REGISTER.md
│   ├── TEAM_ROLES.md
│   ├── EVALUATION_DEMO.md
│   ├── API_SPEC.yaml
│   ├── forecasting/FORECASTING_SPEC.md
│   ├── simulator/SIMULATOR_SPEC.md
│   ├── optimization/OPTIMIZATION_SPEC.md
│   ├── backend/NL_INTERFACE.md
│   ├── frontend/UI_MOCKUPS.md
│   └── ops/DEPLOYMENT_GUIDE.md
├── agents/                               # AI agent coordination
│   ├── AGENT_PROTOCOL.md
│   ├── PROGRESS_TRACKING.md
│   └── CONTEXT_LEDGER.json
├── LICENSE.md
├── CONTRIBUTING.md
└── README.md                             # ← You are here
```

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React / Next.js + Recharts |
| Backend | FastAPI (Python) |
| Forecasting | LightGBM + Prophet |
| Simulation | Python (NumPy / pandas) |
| Optimization | SciPy / PuLP |
| NL Interface | Gemini API (function‑calling) |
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
