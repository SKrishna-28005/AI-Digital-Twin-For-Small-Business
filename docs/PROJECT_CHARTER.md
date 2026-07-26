# Project Charter — AI Digital Twin for Small Businesses

## 1. Vision

Build an **AI‑powered digital twin** that gives small and medium retail/restaurant owners a virtual replica of their business. The owner types a plain‑English question — *"What if I raise prices 10 %?"* — and the system instantly forecasts the impact on sales, profit, and customer volume using real data, transparent economic models, and an optimization engine.

## 2. Problem Statement

Small business owners make high‑stakes decisions (pricing, marketing spend, staffing levels) based on gut instinct or spreadsheet guesswork. Enterprise‑grade planning tools are too expensive and complex. There is no affordable, explainable, AI‑driven "sandbox" where an SME owner can safely experiment with business levers before committing real resources.

## 3. Target Vertical

**Retail / D2C Store / Restaurant** — chosen because:

- Public datasets with the exact levers we need (price, promotions, staffing) exist for retail (Rossmann, Walmart, UCI Online Retail).
- Price elasticity and marketing‑response curves are well‑documented in retail economics, making our assumptions defensible.
- A single vertical lets us build one convincing, polished demo rather than a shallow generic one.
- The architecture is designed so any vertical can be swapped in later.

## 4. Goals

| # | Goal | Measurable Outcome |
|---|------|--------------------|
| G1 | Forecast sales trends | MAPE ≤ 10 % on validation set vs. naïve baseline |
| G2 | Simulate decision impacts | Simulator recovers known synthetic elasticity within 5 % error |
| G3 | Optimize business levers | Optimizer finds profit‑maximizing price within 2 % of analytical optimum on synthetic data |
| G4 | Natural‑language interface | ≥ 90 % intent‑parsing accuracy on a test set of 50 queries |
| G5 | Interactive dashboard | End‑to‑end query → chart update in < 3 seconds |

## 5. Success Criteria

- Forecast accuracy beats a naïve (last‑value / seasonal‑naïve) baseline by ≥ 15 % MAPE.
- Decision simulator validated against synthetic ground truth with known parameters.
- Live demo: type a question → see forecast update → get optimization suggestion.
- All services run on **free‑tier** infrastructure (Vercel, Render/Railway, Supabase/SQLite).
- Clear, honest distinction between real data and calibrated assumptions in the report.

## 6. Scope Boundaries

### In Scope
- One retail/restaurant vertical, end‑to‑end.
- Three levers: price, marketing spend, staffing.
- 2–3 pre‑loaded "demo businesses" (no real multi‑tenant auth/billing).
- Public datasets + synthetic data generator.

### Out of Scope
- Real customer onboarding / billing / multi‑tenancy.
- Causal inference from observational data (we use literature‑sourced coefficients).
- Mobile app.
- Real‑time POS integration.

## 7. Stakeholders

| Role | Responsibility |
|------|---------------|
| Project Lead / PM | Architecture, integration, LLM orchestration |
| Data & Forecasting Engineer | Dataset cleaning, baseline models, backtesting |
| Simulation & Optimization Engineer | Elasticity curves, optimizer, synthetic validation |
| Frontend & Product | Dashboard, chat UI, charts, demo narrative |

## 8. Timeline Overview

| Phase | Weeks | Key Deliverable |
|-------|-------|-----------------|
| 0 — Framing | 1 | Vertical chosen, datasets identified, architecture doc |
| 1 — Data + Forecasting | 2–4 | Cleaned dataset, EDA, LightGBM/Prophet baseline |
| 2 — Simulator | 5–7 | Synthetic generator, impact curves, validation |
| 3 — Optimizer + NL | 8–9 | Working optimizer, LLM intent parser wired via API |
| 4 — Frontend + Integration | 10–11 | Dashboard, chat, end‑to‑end demo |
| 5 — Polish + Evaluation | 12–13 | Metrics writeup, report, slides, rehearsed demo |

## 9. Constraints

- **Budget**: Free‑tier only (Vercel, Render, Supabase free, Gemini API free tier).
- **Team**: 4 people, part‑time (academic project alongside coursework).
- **Duration**: 12–13 weeks.
- **Data**: No proprietary SME data; public datasets + synthetic generation only.
