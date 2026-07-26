# AI Digital Twin for Small Businesses — Complete Project Plan

Group of 4 · AI & Data Science · 3-month build

---

## 1. Tightening the scope

"Small business" is too broad to model credibly in 3 months — a bakery, a SaaS startup, and a trucking company have completely different cost structures. Pick **one vertical** and go deep: **retail / D2C store or restaurant**. Reasons:

- Public datasets with the exact levers you need (price, promotions, staffing) actually exist for retail (Rossmann Store Sales, Walmart Sales Forecasting, UCI Online Retail).
- Price elasticity and marketing-response curves are well documented in retail economics, so your "decision impact" assumptions are defensible in a viva.
- A single vertical lets you build one convincing, polished demo instead of a shallow generic one.

Keep the pitch broad ("AI digital twin for SMEs") but build and demo one vertical end-to-end. This is a framing choice, not a rewrite — the architecture below works for any vertical you swap in later.

## 2. System architecture

Five stages, shown in the diagram above:

1. **User query** — a chat box ("what if I raise prices 10%?") plus a dashboard showing current KPIs.
2. **API orchestrator (FastAPI)** — receives the query, calls an LLM in function-calling mode purely to convert free text into a structured object like `{lever: "price", change_pct: 10}`. The LLM never computes numbers — it only extracts intent. This keeps your forecasts auditable and immune to hallucination.
3. **Forecast & simulation engine** — the core IP. Two parts:
   - A **baseline forecaster** that projects revenue/footfall assuming no decision change (trend + seasonality).
   - A **decision-impact layer** that adjusts the baseline using the parsed lever (see §4).
4. **Optimization engine** — given the simulation as a black-box function, search for the best decision (e.g. the price that maximizes profit, or the marketing budget split that maximizes reach per rupee).
5. **Results dashboard** — before/after forecast charts, KPI deltas (revenue, profit, margin), and a plain-English explanation of why the number moved.

## 3. Data strategy

This is the part most teams underestimate. Real SME data with clean price/staffing/marketing history basically doesn't exist publicly. Use a **two-source approach**:

**A. A public retail dataset for the forecasting model** (so your baseline model is trained on real numbers, not toy data):
- Rossmann Store Sales (Kaggle) — daily sales per store with promotions, competition, holidays. Good for a promo/marketing lever.
- Walmart Sales Forecasting (Kaggle) — weekly sales with markdowns.
- UCI Online Retail — transaction-level, has unit price variation, usable for a price lever.

**B. A synthetic data generator you control, for the decision-impact layer.** Write a small simulator that generates a business's sales history from known ground-truth parameters (elasticity, marketing diminishing-returns curve, staff productivity). This matters because:
- It's the only way to actually *validate* your what-if engine — you know the true answer, so you can check your model recovers it.
- It lets you demo scenarios cleanly without waiting on messy real data.
- Be upfront in your report that the impact coefficients are calibrated from published retail economics research, not learned causally from a few months of data — that's honest methodology and it's *more* defensible than pretending you causally inferred elasticity from 2 years of Kaggle data.

## 4. AI approach per module

**Forecasting (baseline).** Don't over-engineer. A gradient-boosted model (LightGBM/XGBoost) with lag features, rolling averages, and calendar features beats a fragile LSTM on this data size, and it's fast to explain to examiners. Add Prophet as a simple, interpretable second baseline for comparison — that comparison itself becomes a nice section of your report.

**Decision-impact layer.** This is the "digital twin" logic, and it should be transparent math, not a black-box model:
- Price → volume: constant-elasticity demand curve, `volume_new = volume_base × (price_new / price_base) ^ elasticity`, with elasticity as a tunable, sourced-from-literature parameter (typically -0.5 to -2 depending on category).
- Marketing spend → footfall/sales: a diminishing-returns (saturating) response curve, e.g. `lift = max_lift × (1 - e^(-k × spend))`.
- Headcount → capacity/service level → sales: a simple productivity curve capping throughput per employee, with a queueing-style penalty when understaffed.
- Combine: baseline forecast × price effect × marketing effect × staffing effect, with the option to layer scenarios (all three levers at once).

**Optimization.** Once the simulator is a callable function `f(price, marketing_spend, headcount) → profit`, optimization is straightforward: grid search for a single lever, `scipy.optimize` (bounded) for continuous levers, or a small linear program (PuLP) for budget-allocation-across-channels problems. This is genuinely a good place to show off — your algorithmic trading / backtesting experience with signal analysis and optimization translates directly to tuning and validating this layer, so it's worth claiming as your own module if you want a hands-on part beyond architecture and integration.

**Natural-language interface.** Use an LLM in strict function-calling / structured-output mode (you've already built a FastAPI + Gemini RAG pipeline before, so this reuses a stack you know) to map free text to a fixed schema of supported levers. Reject or ask for clarification on anything outside the schema — don't let the LLM freelance on numbers.

## 5. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Backend | FastAPI | You've used it before; async, fast, plays well with ML libraries |
| Forecasting | LightGBM + Prophet | Fast, interpretable, strong baselines |
| Simulation | Plain Python (NumPy/pandas) | Transparent math, easy to unit-test against synthetic ground truth |
| Optimization | SciPy / PuLP | No need for heavier solvers at this scale |
| NL interface | Gemini or Claude API, function-calling / structured output mode | Cheap, fast, matches prior RAG experience |
| Frontend | React (or Next.js) + a charting lib (Recharts/Plotly) | Standard, fast to vibe-code, good demo polish |
| DB | Postgres (or SQLite for the demo) | Store business configs, historical + synthetic data |
| Deployment | Vercel (frontend) + Render/Railway (backend) | You've deployed on Vercel before; low-friction for a demo |

Skip building real multi-tenant auth/billing — pre-load 2–3 "demo businesses" instead. Grading weight is on the AI core, not SaaS plumbing; a thin, fake-but-clean multi-tenant *illusion* is enough.

## 6. Team roles (4 people)

Rough split — adjust to actual teammate strengths:

1. **Data & forecasting** — dataset cleaning, baseline forecasting models, backtesting/evaluation (MAPE/RMSE vs naive baseline).
2. **Simulation & optimization** — decision-impact layer, elasticity/marketing curves, optimizer, validation against synthetic ground truth.
3. **Backend & LLM orchestration** — FastAPI service, NL intent parsing, gluing forecasting + simulation + optimization into one API.
4. **Frontend & product** — dashboard, chat UI, charts, demo narrative, report/slide design.

Given your architectural/managerial style and existing FastAPI + LLM + quant-optimization background, **role 3 (backend & LLM orchestration) plus overall integration lead** is a natural fit for you, with light involvement steering role 2's optimization work. That leaves the two teammates strongest in classical ML/stats to own forecasting and the decision-impact math full-time.

## 7. Timeline (12–13 weeks)

| Phase | Weeks | Deliverable |
|---|---|---|
| 0. Framing | 1 | Vertical chosen, datasets identified, architecture doc, role split — Review 1 proposal |
| 1. Data + baseline forecasting | 2–4 | Cleaned dataset, EDA, LightGBM/Prophet baseline with backtest metrics |
| 2. Decision-impact simulator | 5–7 | Synthetic data generator, elasticity/marketing/staffing curves, validated against known ground truth |
| 3. Optimization + NL interface | 8–9 | Working optimizer, LLM intent parser wired to the simulator via API — Review 2 (working core) |
| 4. Frontend + integration | 10–11 | Dashboard, chat, end-to-end demo across 2–3 preloaded businesses |
| 5. Polish + evaluation + writing | 12–13 | Metrics writeup, report, slides, rehearsed demo script, buffer for exams |

Build in a buffer week somewhere around weeks 6–9 for internals/exams — this is the phase most likely to slip.

## 8. Risks & mitigations

- **No real causal data for price/marketing effects.** Mitigation: be explicit that the impact layer uses literature-sourced coefficients validated against synthetic ground truth, not learned causal inference. Frame this as a design decision, not a limitation you're hiding.
- **Scope creep into "real SaaS."** Mitigation: hardcode 2–3 demo businesses; skip billing/multi-tenant auth entirely.
- **LLM cost/latency/hallucination in the NL layer.** Mitigation: use it only for intent parsing into a fixed schema; all numbers come from your own deterministic code.
- **Uneven teammate contribution across 3 months.** Mitigation: weekly 20-minute syncs with a shared checklist (even informal, e.g. a shared doc), since forecasting/simulation/backend/frontend are fairly decoupled and can be reviewed independently.

## 9. Differentiators worth adding if time allows

- **Explainability panel** — SHAP values on the forecasting model showing which factors drove a scenario's outcome. Strong synergy with an AI & DS syllabus and cheap to add once the model exists.
- **Confidence intervals / risk framing** — "70% chance profit increases" rather than a single point estimate, using your forecasting model's residual distribution.
- **Side-by-side scenario comparison** — compare 2–3 what-ifs in one view instead of one at a time.
- **Anomaly detection** — flag unusual sales patterns in the historical data as a bonus module.

## 10. Evaluation & demo strategy

For the viva, be ready to show, in this order:
1. Forecast accuracy vs a naive baseline (MAPE/RMSE) — proves the forecasting half is real ML, not decoration.
2. A synthetic-data sanity check — feed the simulator a known elasticity, show it recovers a sensible price-profit curve with a clear optimum. This is your strongest "proof it isn't just an LLM guessing" moment.
3. A live what-if query end-to-end — type a question, watch the forecast update, see the optimizer suggest a decision.
4. One paragraph, upfront, on what's real data vs. calibrated assumption — examiners respect honesty about scope far more than an overclaimed "fully causal AI system."
