# Evaluation & Demo Script

## 1. Overview

This document outlines the evaluation criteria, demo flow, and presentation script for the viva / final presentation. The demo should be rehearsed at least twice before the actual presentation.

## 2. Evaluation Criteria

### 2.1 Technical Metrics

| Area | Metric | Target | Evidence |
|------|--------|--------|----------|
| Forecasting | MAPE on test set | ≤ 10% | Evaluation report JSON |
| Forecasting | MAPE improvement over naïve | ≥ 15 pp | Side‑by‑side comparison table |
| Simulator | Recovery of synthetic elasticity | Within 5% | Validation test output |
| Optimizer | Profit within analytical optimum | Within 2% | Validation test output |
| NL Interface | Intent parsing accuracy | ≥ 90% on 50 queries | Test set results |
| Performance | End‑to‑end latency | < 3 seconds | Timed demo |

### 2.2 Qualitative Criteria

| Area | What Examiners Look For |
|------|------------------------|
| **Honesty** | Clear distinction between real data and calibrated assumptions |
| **Architecture** | Clean separation of concerns, well‑defined interfaces |
| **Code quality** | Modular, tested, documented |
| **Demo polish** | Smooth, professional, no crashes |
| **Depth of understanding** | Each team member can explain their module's internals |

## 3. Demo Flow (15–20 minutes)

### Slide 1: Title & Team (1 min)
- Project name, team members, roles.
- One‑sentence pitch: *"An AI digital twin that lets small business owners test decisions before committing real resources."*

### Slide 2: Problem & Solution (2 min)
- Problem: SME owners make gut‑instinct decisions. Enterprise tools are too expensive.
- Solution: AI‑powered sandbox — type a question, see the impact instantly.
- Vertical: Retail / restaurant (explain why).

### Slide 3: Architecture Diagram (2 min)
- Show the 5‑stage system diagram from `ARCHITECTURE.md`.
- Emphasize: LLM for intent only, deterministic math for numbers.

### Slide 4: Data Strategy (1 min)
- Two‑source approach: real data for forecasting, synthetic for validation.
- Be upfront: impact coefficients are literature‑sourced, not causally inferred.

### Live Demo Part 1: Forecast Accuracy (3 min)
```
1. Open the dashboard, select "Urban Café".
2. Show the baseline forecast chart.
3. Switch to a metrics view: MAPE = X%, vs naïve baseline = Y%.
4. Show the comparison table: LightGBM vs Prophet vs Naïve.
5. Key talking point: "Our model beats the naive baseline by Z%."
```

### Live Demo Part 2: Synthetic Validation (2 min)
```
1. Show the synthetic data generator output.
2. Feed a known elasticity (ε = −1.2) into the simulator.
3. Show the price‑profit curve with a clear optimum.
4. Key talking point: "We can verify our simulator because we know the
   ground truth. It recovers the true elasticity within 3%."
```

### Live Demo Part 3: End‑to‑End What‑If Query (3 min)
```
1. Type: "What if I raise prices 10%?"
2. Show the LLM parsing the intent into structured JSON.
3. Show the forecast chart updating with the adjusted line.
4. Show KPI delta cards: revenue −3.2%, profit +1.9%, volume −11.4%.
5. Show the plain-English explanation panel.
6. Key talking point: "Every number comes from our deterministic model.
   The LLM only extracted the question — it never computed anything."
```

### Live Demo Part 4: Optimization (2 min)
```
1. Click "Find Optimal Price".
2. Show the profit curve chart with the optimal marker at +7.5%.
3. Key talking point: "The optimizer searched 61 price points and found
   the maximum profit at a 7.5% increase."
```

### Slide 5: What's Real vs. What's Assumed (1 min)
- **Real**: Sales data from Kaggle, trained ML model, deterministic formulas.
- **Assumed**: Elasticity coefficients, marketing response curves (sourced from literature).
- **Honest framing**: *"This is a design choice, not a limitation we're hiding."*

### Slide 6: Tech Stack & Deployment (1 min)
- Show the tech stack table.
- Mention: runs entirely on free‑tier services.

### Q&A Preparation (5 min)
- Be ready for: *"How do you know the elasticity is correct?"* → Synthetic validation.
- Be ready for: *"Why not use LSTM?"* → LightGBM beats LSTM on this data size, faster, more explainable.
- Be ready for: *"Is this a real product?"* → Academic demo, but architecture is production‑ready.

## 4. Demo Checklist

### Before the Demo
- [ ] Backend is running and warm (ping it 5 min before).
- [ ] Frontend is deployed and accessible.
- [ ] Demo businesses are seeded in the database.
- [ ] Gemini API key is valid and within rate limits.
- [ ] Internet connection is stable (have a backup hotspot).
- [ ] Slides are loaded and tested on the presentation screen.
- [ ] Each team member knows their speaking part.

### During the Demo
- [ ] Keep a terminal open showing backend logs (shows the system is real).
- [ ] If something fails, have a pre‑recorded video backup.
- [ ] Don't read from slides — speak naturally.

### After the Demo
- [ ] Be ready to show code if asked.
- [ ] Be ready to explain any module's internals.
- [ ] Have the evaluation metrics report open.

## 5. Backup Plan

| Failure | Backup |
|---------|--------|
| Backend is down (cold start) | Pre‑recorded video of the full demo flow |
| Gemini API is unavailable | Show structured JSON manually, explain the NL layer |
| Database is empty | Run `seed_demo_businesses.py` live |
| Internet is down | Run everything locally (localhost) |

## 6. Individual Speaking Parts

| Part | Speaker | Duration |
|------|---------|----------|
| Problem & solution | Role 3 (Backend Lead) | 2 min |
| Data strategy & forecasting | Role 1 (Data Engineer) | 3 min |
| Simulator & optimizer | Role 2 (Simulation Engineer) | 3 min |
| Live demo operation | Role 3 (Backend Lead) | 5 min |
| Frontend & UX walkthrough | Role 4 (Frontend Engineer) | 2 min |
| Honesty slide & conclusion | Role 3 (Backend Lead) | 1 min |
