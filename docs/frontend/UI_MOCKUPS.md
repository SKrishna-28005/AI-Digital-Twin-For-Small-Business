# Frontend UI Mockups & Design Specification

## 1. Overview

The frontend is a **React / Next.js** application providing two core experiences:
1. **Business Selector** — choose from pre‑loaded demo businesses.
2. **Dashboard** — interactive KPI dashboard with a chat interface for natural‑language queries, forecast charts, and scenario comparison.

## 2. Design System

### 2.1 Color Palette

| Token | Hex | Usage |
|-------|-----|-------|
| `--primary` | `#6366F1` (Indigo 500) | Buttons, active states, chart accent |
| `--primary-dark` | `#4338CA` (Indigo 700) | Hover states, headers |
| `--secondary` | `#10B981` (Emerald 500) | Positive KPI deltas, success states |
| `--danger` | `#EF4444` (Red 500) | Negative KPI deltas, errors |
| `--warning` | `#F59E0B` (Amber 500) | Warnings, moderate changes |
| `--bg-primary` | `#0F172A` (Slate 900) | Main background (dark mode) |
| `--bg-secondary` | `#1E293B` (Slate 800) | Card backgrounds |
| `--bg-tertiary` | `#334155` (Slate 700) | Input fields, hover surfaces |
| `--text-primary` | `#F8FAFC` (Slate 50) | Primary text |
| `--text-secondary` | `#94A3B8` (Slate 400) | Secondary text, labels |
| `--border` | `#475569` (Slate 600) | Borders, dividers |

### 2.2 Typography

| Element | Font | Size | Weight |
|---------|------|------|--------|
| Headings | Inter | 24–32px | 700 |
| Body | Inter | 14–16px | 400 |
| Labels | Inter | 12px | 500 |
| Monospace (code/numbers) | JetBrains Mono | 14px | 400 |

### 2.3 Spacing & Layout

- Base unit: 4px.
- Card padding: 24px.
- Card border‑radius: 12px.
- Gap between cards: 16px.
- Max content width: 1280px, centered.

## 3. Page Layouts

### 3.1 Landing / Business Selector (`/`)

```
┌────────────────────────────────────────────────────────┐
│  🔮 AI Digital Twin for Small Businesses               │
│  ─────────────────────────────────────────             │
│                                                        │
│  Choose a demo business to explore:                    │
│                                                        │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐     │
│  │ ☕ Urban     │ │ 🏬 Suburban │ │ 🛒 Online   │     │
│  │    Café     │ │   Retail    │ │   D2C       │     │
│  │             │ │   Store     │ │   Brand     │     │
│  │ High        │ │ Medium      │ │ High        │     │
│  │ elasticity  │ │ elasticity  │ │ elasticity  │     │
│  │             │ │             │ │             │     │
│  │ [Explore →] │ │ [Explore →] │ │ [Explore →] │     │
│  └─────────────┘ └─────────────┘ └─────────────┘     │
│                                                        │
│  Footer: Built with LightGBM, Prophet, FastAPI         │
└────────────────────────────────────────────────────────┘
```

### 3.2 Main Dashboard (`/dashboard?business=demo_urban_cafe`)

```
┌────────────────────────────────────────────────────────────────────┐
│  🔮 AI Digital Twin          Urban Café  ▾       [← Back]         │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐                     │
│  │Revenue │ │Profit  │ │Volume  │ │Margin  │   ← KPI Delta Cards │
│  │₹45.2K  │ │₹12.8K  │ │3,200   │ │28.3%   │                     │
│  │ +8.2%  │ │ +5.1%  │ │ -2.9%  │ │ +1.2pp │                     │
│  └────────┘ └────────┘ └────────┘ └────────┘                     │
│                                                                    │
│  ┌─────────────────────────────────────────────────────┐          │
│  │  📈 Forecast Chart (Recharts LineChart)             │          │
│  │                                                     │          │
│  │  ── Baseline (blue)                                 │          │
│  │  ── Adjusted (green/red)                            │          │
│  │  ░░ Confidence band (shaded)                        │          │
│  │                                                     │          │
│  │  [30d] [60d] [90d]   Horizon selector               │          │
│  └─────────────────────────────────────────────────────┘          │
│                                                                    │
│  ┌─────────────────────────┐ ┌─────────────────────────┐         │
│  │ 💬 Chat Interface       │ │ ⚙ Lever Sliders         │         │
│  │                         │ │                          │         │
│  │ You: What if I raise    │ │ Price change:  [──●──]   │         │
│  │ prices 10%?             │ │               +10%       │         │
│  │                         │ │                          │         │
│  │ Twin: Raising prices by │ │ Marketing:    [──●──]   │         │
│  │ 10% would decrease      │ │               ₹3,000    │         │
│  │ volume by 11.4% but     │ │                          │         │
│  │ increase profit by 1.9% │ │ Staff count:  [──●──]   │         │
│  │                         │ │               18         │         │
│  │ [Type a question...]    │ │                          │         │
│  │         [Send]          │ │ [Run Simulation]         │         │
│  └─────────────────────────┘ └─────────────────────────┘         │
│                                                                    │
│  ┌─────────────────────────────────────────────────────┐          │
│  │  📊 Explanation Panel                               │          │
│  │                                                     │          │
│  │  "Raising prices by 10% is expected to decrease     │          │
│  │   revenue by 3.2% due to a price elasticity of      │          │
│  │   −1.2. Volume would decrease by 11.4%. Net profit  │          │
│  │   is projected to increase by 1.9%."                │          │
│  │                                                     │          │
│  │  Price Effect: −11.4%  │  Marketing: +0%  │  Staff: +0%       │
│  └─────────────────────────────────────────────────────┘          │
└────────────────────────────────────────────────────────────────────┘
```

## 4. Component Inventory

| Component | Description | Props |
|-----------|-------------|-------|
| `BusinessCard` | Clickable card for business selection | `name, icon, description, elasticityLevel, onSelect` |
| `KPIDeltaCard` | Shows a metric with its change | `label, value, delta, deltaDirection` |
| `ForecastChart` | Line chart with baseline + adjusted + confidence bands | `baseline, adjusted, horizon` |
| `ChatInterface` | Chat‑style input + message history | `messages, onSend, isLoading` |
| `LeverSliders` | Three range sliders for price/marketing/staffing | `values, onChange, config` |
| `ExplanationPanel` | Renders plain‑English explanation + lever effect breakdown | `explanation, leverEffects` |
| `ProfitCurveChart` | Shows optimizer's profit curve for single‑lever sweep | `profitCurve, optimalValue` |
| `ScenarioComparison` | Side‑by‑side two‑scenario chart (stretch goal) | `scenarioA, scenarioB` |
| `Navbar` | Top navigation bar with business selector dropdown | `currentBusiness, businesses` |
| `LoadingSpinner` | Animated spinner for async operations | `size` |

## 5. State Management

```
AppState = {
    selectedBusiness: Business | null,
    baselineForecast: ForecastPoint[],
    simulationResult: SimulateResponse | null,
    optimizationResult: OptimizeResponse | null,
    chatMessages: ChatMessage[],
    leverValues: { price_change_pct, marketing_spend, staff_count },
    isLoading: boolean,
    error: string | null,
    horizonDays: 30 | 60 | 90,
}
```

**State tool**: React Context with `useReducer` (lightweight, no external dependency).

## 6. API Integration

| Frontend Action | API Call | State Update |
|----------------|----------|-------------|
| Select business | `GET /api/businesses/{id}` + `GET /api/forecast/{id}` | Set `selectedBusiness`, `baselineForecast` |
| Move slider + click "Run Simulation" | `POST /api/simulate` | Set `simulationResult` |
| Send chat message | `POST /api/query` | Append to `chatMessages`, set result |
| Request optimization | `POST /api/optimize` | Set `optimizationResult` |

## 7. Responsive Design

| Breakpoint | Layout |
|-----------|--------|
| Desktop (≥ 1024px) | 2‑column: chart full width, chat + sliders side by side |
| Tablet (768–1023px) | Chat and sliders stack vertically below chart |
| Mobile (< 768px) | Single column, all components stacked |

## 8. Animations & Micro‑Interactions

| Element | Animation |
|---------|-----------|
| KPI delta cards | Counter animation (0 → value) on load/update |
| Forecast chart | Smooth line transition when adjusted forecast changes |
| Chat messages | Fade‑in from bottom |
| Business cards | Scale up on hover (1.0 → 1.03) |
| Loading states | Pulsing skeleton placeholders |
| Lever sliders | Real‑time value tooltip on drag |

## 9. Accessibility

- All interactive elements have `aria-label` attributes.
- Color contrast ratio ≥ 4.5:1 (WCAG AA).
- Keyboard navigation for sliders and chat input.
- Screen‑reader‑friendly KPI announcements.
