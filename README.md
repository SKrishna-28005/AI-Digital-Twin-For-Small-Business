# AI Digital Twin for Small Businesses

## 📖 Overview
This project develops an **AI‑powered digital twin** for small and medium enterprises (SMEs), focusing on the **retail/restaurant vertical**. A digital twin is a virtual replica of a business that enables owners to experiment with “what‑if” scenarios — such as raising prices, adjusting staffing, or increasing marketing spend — and immediately see the impact on sales, profitability, and customer outcomes. The system combines real datasets with synthetic simulation to provide transparent, defensible, and interactive decision support.

## 🎯 Goals
- Forecast sales trends using public retail datasets.
- Simulate decision impacts with transparent economic models.
- Optimize business levers (price, marketing, staffing) for maximum profit.
- Provide a natural language interface and interactive dashboard for SMEs.

## 🧩 System Architecture
1. **User Query Interface** → Chat box + KPI dashboard.  
2. **API Orchestrator (FastAPI)** → Converts free text into structured parameters.  
3. **Forecasting Engine** → Baseline sales prediction using LightGBM + Prophet.  
4. **Decision‑Impact Simulator** → Transparent math for price elasticity, marketing response, and staffing productivity.  
5. **Optimization Layer** → Finds the best decision using SciPy/PuLP.  
6. **Results Dashboard** → Forecast charts, KPI deltas, plain‑English explanations.

## 📊 Data Strategy
- **Public datasets**:  
  - Rossmann Store Sales (Kaggle)  
  - Walmart Recruiting – Store Sales Forecasting (Kaggle)  
  - UCI Online Retail (UCI ML Repository)  
- **Synthetic dataset**: Generated with tunable parameters (elasticity, marketing diminishing returns, staffing productivity).  
- **Optional enrichment**: Holiday calendars, weather data, economic indicators.

## 🛠️ Tech Stack
- **Backend**: FastAPI  
- **Forecasting**: LightGBM + Prophet  
- **Simulation**: Python (NumPy/pandas)  
- **Optimization**: SciPy / PuLP  
- **NL Interface**: Gemini/Claude API (function‑calling mode)  
- **Frontend**: React/Next.js + Recharts/Plotly  
- **Database**: Postgres/SQLite  
- **Deployment**: Vercel (frontend) + Render/Railway (backend)

## 👥 Team Roles
- **Data & Forecasting** → Dataset cleaning, baseline forecasting, backtesting.  
- **Simulation & Optimization** → Elasticity/marketing curves, optimizer, validation.  
- **Backend & LLM Orchestration** → FastAPI service, intent parsing, integration.  
- **Frontend & Product** → Dashboard, chat UI, charts, demo narrative.

## 🚀 Demo Strategy
- Show forecast accuracy vs naive baseline.  
- Validate simulator with synthetic elasticity curves.  
- Run a live “what‑if” query end‑to‑end.  
- Present clear distinction between real data and calibrated assumptions.

---

### 📌 License
This project is for academic and demonstration purposes.  
