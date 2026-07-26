# Risk & Mitigation Register

## Overview

This register tracks identified project risks, their likelihood, impact, mitigation strategies, and current status. Updated regularly throughout the project lifecycle.

---

## Risk Matrix

| Likelihood ↓ / Impact → | Low | Medium | High |
|--------------------------|-----|--------|------|
| **High** | Monitor | Mitigate | Mitigate urgently |
| **Medium** | Accept | Mitigate | Mitigate urgently |
| **Low** | Accept | Monitor | Mitigate |

---

## Risk Register

### R‑01: No Real Causal Data for Price / Marketing Effects

| Field | Value |
|-------|-------|
| **Category** | Data |
| **Likelihood** | Certain |
| **Impact** | High |
| **Description** | Public datasets don't have controlled experiments for price/marketing/staffing. We cannot learn causal elasticity from observational data. |
| **Mitigation** | Use literature‑sourced coefficients (published retail economics) calibrated against synthetic ground truth. Be explicit in the report that impact parameters are assumed, not inferred. Frame as a design decision, not a hidden limitation. |
| **Owner** | Simulation & Optimization Engineer |
| **Status** | 🟢 Mitigated by design |

---

### R‑02: Scope Creep into "Real SaaS"

| Field | Value |
|-------|-------|
| **Category** | Scope |
| **Likelihood** | Medium |
| **Impact** | High |
| **Description** | Team may be tempted to build real multi‑tenant auth, billing, user onboarding — consuming time without adding AI/ML value. |
| **Mitigation** | Hardcode 2–3 demo businesses. Skip billing, registration, and multi‑tenant auth entirely. A thin, fake‑but‑clean multi‑tenant illusion is sufficient for grading. |
| **Owner** | Project Lead |
| **Status** | 🟢 Boundary set in PROJECT_CHARTER |

---

### R‑03: LLM Cost / Latency / Hallucination

| Field | Value |
|-------|-------|
| **Category** | Technical |
| **Likelihood** | Medium |
| **Impact** | Medium |
| **Description** | Gemini free tier has rate limits (15 RPM). LLM might hallucinate numerical values if not properly constrained. Latency may be variable. |
| **Mitigation** | Use LLM only for intent parsing into a fixed schema — never for numerical computation. Implement exponential backoff for rate limits. Cache repeated queries. All numbers come from deterministic code. |
| **Owner** | Backend / LLM Orchestration Engineer |
| **Status** | 🟡 Requires implementation |

---

### R‑04: Uneven Teammate Contribution

| Field | Value |
|-------|-------|
| **Category** | Team |
| **Likelihood** | Medium |
| **Impact** | Medium |
| **Description** | Over a 3‑month project, some teammates may disengage during exam periods or due to competing priorities. |
| **Mitigation** | Weekly 20‑minute syncs with a shared checklist. Modules are fairly decoupled (forecasting / simulation / backend / frontend), so they can be reviewed independently. Use `agents/PROGRESS_TRACKING.md` for visibility. |
| **Owner** | Project Lead |
| **Status** | 🟡 Process to be established |

---

### R‑05: Render Free Tier Cold Start Latency

| Field | Value |
|-------|-------|
| **Category** | Infrastructure |
| **Likelihood** | Certain |
| **Impact** | Low |
| **Description** | Render free tier spins down after 15 minutes of inactivity. First request after sleep takes ~30 seconds. |
| **Mitigation** | Add a loading spinner in the frontend for cold starts. Optionally set up a cron ping (UptimeRobot, free) to keep the backend warm during demo windows. Document this in the demo script. |
| **Owner** | Ops / Deployment Engineer |
| **Status** | 🟢 Accepted |

---

### R‑06: Supabase Free Tier Storage Limits

| Field | Value |
|-------|-------|
| **Category** | Infrastructure |
| **Likelihood** | Low |
| **Impact** | Medium |
| **Description** | Supabase free tier allows 500 MB storage. Full merged dataset may approach this limit. |
| **Mitigation** | Store only demo business data in Supabase (small subset). Keep full dataset as local CSV. Use SQLite for development. Monitor usage in Supabase dashboard. |
| **Owner** | Data & Forecasting Engineer |
| **Status** | 🟢 Mitigated by design |

---

### R‑07: Model Accuracy Below Threshold

| Field | Value |
|-------|-------|
| **Category** | Technical |
| **Likelihood** | Low |
| **Impact** | High |
| **Description** | LightGBM may not achieve ≤ 10% MAPE on certain stores or datasets. |
| **Mitigation** | Use multiple datasets and report accuracy per source. Select the best‑performing stores for the demo. Add Prophet as a fallback comparison. Document any limitations honestly. |
| **Owner** | Data & Forecasting Engineer |
| **Status** | 🟡 Requires evaluation |

---

### R‑08: API Key Exposure

| Field | Value |
|-------|-------|
| **Category** | Security |
| **Likelihood** | Low |
| **Impact** | High |
| **Description** | Gemini API key accidentally committed to Git or exposed in frontend code. |
| **Mitigation** | Store keys in `.env` (git‑ignored). Use `.env.example` as template. Backend‑only access to LLM. Add `GEMINI_API_KEY` to `.gitignore`. Pre‑commit hook to scan for secrets (optional). |
| **Owner** | Backend / LLM Orchestration Engineer |
| **Status** | 🟡 Requires .gitignore setup |

---

### R‑09: Dataset Download / Access Issues

| Field | Value |
|-------|-------|
| **Category** | Data |
| **Likelihood** | Low |
| **Impact** | Medium |
| **Description** | Kaggle or UCI datasets may become unavailable or change format. |
| **Mitigation** | Keep local copies of raw zip files. Synthetic generator works independently and provides a complete fallback. Document exact dataset versions used. |
| **Owner** | Data & Forecasting Engineer |
| **Status** | 🟢 Local copies exist |

---

### R‑10: Timeline Slip (Exams / Internals)

| Field | Value |
|-------|-------|
| **Category** | Schedule |
| **Likelihood** | High |
| **Impact** | Medium |
| **Description** | Academic commitments during weeks 6–9 may slow progress. |
| **Mitigation** | Build in a buffer week around weeks 6–9. Front‑load data and forecasting work. Keep the frontend as a last‑phase sprint (can be polished quickly with React boilerplate). |
| **Owner** | Project Lead |
| **Status** | 🟡 Timeline includes buffer |

---

## Status Legend

| Icon | Meaning |
|------|---------|
| 🟢 | Mitigated or accepted |
| 🟡 | Mitigation in progress |
| 🔴 | Unmitigated — needs attention |
