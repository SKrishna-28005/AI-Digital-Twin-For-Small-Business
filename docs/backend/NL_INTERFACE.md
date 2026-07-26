# Natural‑Language Interface Specification

## 1. Overview

The NL interface uses an LLM (Gemini or Claude) in **function‑calling / structured output mode** to convert free‑text user queries into a fixed JSON schema of supported business levers. The LLM **never computes numbers** — it only extracts intent. All numerical computation is handled by the deterministic forecasting, simulation, and optimization engines.

## 2. Design Principles

1. **Intent extraction only**: The LLM maps natural language to structured parameters. It does not produce forecasts, calculations, or business advice.
2. **Fixed schema**: Only a predefined set of levers and actions is supported. Out‑of‑scope queries are rejected with a helpful clarification.
3. **Auditability**: Every LLM call is logged with the raw query, parsed output, and latency for debugging and evaluation.
4. **Cost control**: Use free‑tier Gemini API; fallback to Claude if needed. Short system prompts to minimize token usage.

## 3. Supported Actions & Schema

### 3.1 Action: `simulate`

User wants to see the impact of a decision change.

```json
{
    "action": "simulate",
    "store_id": "demo_urban_cafe",
    "levers": {
        "price_change_pct": 10.0,
        "marketing_spend": 5000.0,
        "staff_count": 22
    },
    "horizon_days": 30
}
```

### 3.2 Action: `optimize`

User wants a recommendation for the best lever setting.

```json
{
    "action": "optimize",
    "store_id": "demo_urban_cafe",
    "lever": "price",
    "horizon_days": 30
}
```

### 3.3 Action: `forecast`

User wants to see the baseline forecast without any changes.

```json
{
    "action": "forecast",
    "store_id": "demo_urban_cafe",
    "horizon_days": 30
}
```

### 3.4 Action: `compare`

User wants to compare two scenarios side by side.

```json
{
    "action": "compare",
    "store_id": "demo_urban_cafe",
    "scenario_a": { "price_change_pct": 5.0 },
    "scenario_b": { "price_change_pct": 15.0 },
    "horizon_days": 30
}
```

### 3.5 Action: `clarify`

LLM cannot parse the query or it falls outside the supported schema.

```json
{
    "action": "clarify",
    "message": "I can help with price, marketing spend, and staffing decisions. Could you rephrase your question using one of these levers?"
}
```

## 4. LLM Configuration

### 4.1 System Prompt

```
You are a business query parser for a digital twin system. Your ONLY job is to
extract the user's intent and convert it into a structured JSON object.

Supported actions: simulate, optimize, forecast, compare.
Supported levers: price_change_pct (float), marketing_spend (float), staff_count (int).
Supported stores: demo_urban_cafe, demo_suburban_retail, demo_online_d2c.

Rules:
1. NEVER compute numbers, give business advice, or generate forecasts.
2. If the query is ambiguous, return action "clarify" with a helpful message.
3. If a lever value is not explicitly stated, DO NOT guess — ask for clarification.
4. Default horizon_days to 30 if not specified.
5. Map synonyms: "employees" → staff_count, "advertising" → marketing_spend,
   "cost" → price_change_pct, etc.
```

### 4.2 Function‑Calling Definition (Gemini)

```python
tools = [
    {
        "function_declarations": [
            {
                "name": "parse_business_query",
                "description": "Parse a natural-language business query into structured parameters.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "action": {
                            "type": "string",
                            "enum": ["simulate", "optimize", "forecast", "compare", "clarify"]
                        },
                        "store_id": { "type": "string" },
                        "levers": {
                            "type": "object",
                            "properties": {
                                "price_change_pct": { "type": "number" },
                                "marketing_spend": { "type": "number" },
                                "staff_count": { "type": "integer" }
                            }
                        },
                        "lever": { "type": "string" },
                        "horizon_days": { "type": "integer", "default": 30 },
                        "scenario_a": { "type": "object" },
                        "scenario_b": { "type": "object" },
                        "message": { "type": "string" }
                    },
                    "required": ["action"]
                }
            }
        ]
    }
]
```

### 4.3 API Call (Python)

```python
import google.generativeai as genai

genai.configure(api_key=os.environ["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-1.5-flash", tools=tools)

def parse_query(user_text: str, store_id: str = None) -> dict:
    """Parse free-text query into structured business intent."""
    chat = model.start_chat()
    response = chat.send_message(user_text)
    
    # Extract function call
    fc = response.candidates[0].content.parts[0].function_call
    parsed = dict(fc.args)
    
    # Override store_id if provided by frontend context
    if store_id:
        parsed["store_id"] = store_id
    
    return parsed
```

## 5. Example Query Mappings

| User Query | Parsed Output |
|-----------|---------------|
| "What if I raise prices 10%?" | `{ action: "simulate", levers: { price_change_pct: 10 } }` |
| "Show me the forecast for next month" | `{ action: "forecast", horizon_days: 30 }` |
| "What's the best price to maximize profit?" | `{ action: "optimize", lever: "price" }` |
| "Compare 5% vs 15% price increase" | `{ action: "compare", scenario_a: { price_change_pct: 5 }, scenario_b: { price_change_pct: 15 } }` |
| "Should I hire more people?" | `{ action: "clarify", message: "How many additional staff are you considering? I can simulate specific staffing levels." }` |
| "What's the weather tomorrow?" | `{ action: "clarify", message: "I can help with price, marketing, and staffing decisions. Could you rephrase?" }` |
| "Double our marketing budget" | `{ action: "simulate", levers: { marketing_spend: <2x current> } }` |
| "Cut staff by 3 and raise prices 5%" | `{ action: "simulate", levers: { price_change_pct: 5, staff_count: <current - 3> } }` |

## 6. Error Handling & Fallbacks

| Scenario | Handling |
|----------|---------|
| LLM API timeout (> 5 s) | Return error, prompt user to retry |
| LLM returns malformed JSON | Retry once; if still malformed, return `clarify` action |
| Query outside schema | Return `clarify` with helpful message |
| LLM API rate limit | Queue and retry with exponential backoff (max 3 retries) |
| LLM API key missing | Return 500 with "NL service unavailable" |

## 7. Evaluation

### 7.1 Test Set

Create a set of **50 diverse test queries** covering:
- Simple single‑lever queries (20)
- Multi‑lever queries (10)
- Optimization requests (5)
- Comparison requests (5)
- Ambiguous / out‑of‑scope queries (10)

### 7.2 Metrics

| Metric | Target |
|--------|--------|
| Action classification accuracy | ≥ 95% |
| Lever extraction accuracy | ≥ 90% |
| Correct clarification on ambiguous queries | ≥ 80% |
| Average latency | < 1 second |

### 7.3 Logging

Every NL parse call is logged:

```json
{
    "timestamp": "2024-01-15T10:30:00Z",
    "user_query": "What if I raise prices 10%?",
    "parsed_output": { "action": "simulate", "levers": { "price_change_pct": 10 } },
    "latency_ms": 450,
    "model": "gemini-1.5-flash",
    "tokens_used": 120
}
```

## 8. Cost Estimate (Free Tier)

| Provider | Free Tier Limit | Expected Usage | Feasibility |
|----------|----------------|----------------|-------------|
| Gemini 1.5 Flash | 15 RPM, 1M tokens/day | ~100 queries/day demo | ✅ Well within limits |
| Claude 3 Haiku | 5 RPM free (via API credits) | Fallback only | ✅ Sufficient |
