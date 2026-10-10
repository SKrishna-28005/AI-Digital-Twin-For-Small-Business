"""Pydantic request/response models matching docs/API_SPEC.yaml."""
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator


class Business(BaseModel):
    business_id: str
    name: str
    region: str
    base_price: float
    price_elasticity: float
    base_marketing_spend: float
    marketing_max_lift: float
    marketing_k: float
    base_staff_count: int
    staff_productivity: float
    wage_per_employee: float
    fixed_costs: float
    cogs_ratio: Optional[float] = 0.30


class ForecastPoint(BaseModel):
    date: str
    predicted_sales: float
    lower_bound: float
    upper_bound: float


class ForecastResponse(BaseModel):
    store_id: str
    model: str = "xgboost"
    horizon_days: int
    forecast: list[ForecastPoint]


class SimulateRequest(BaseModel):
    store_id: str
    price_change_pct: float = 0.0
    marketing_spend: Optional[float] = None
    staff_count: Optional[int] = None
    horizon_days: int = Field(default=30, ge=1, le=90)

    @field_validator("price_change_pct")
    @classmethod
    def price_within_bounds(cls, v: float) -> float:
        if v < -90.0 or v > 200.0:
            raise ValueError("price_change_pct must be between -90 and 200")
        return v


class AdjustedForecastPoint(BaseModel):
    date: str
    adjusted_sales: float
    adjusted_profit: float


class KpiDeltas(BaseModel):
    revenue_change_pct: float
    profit_change_pct: float
    volume_change_pct: float


class LeverEffects(BaseModel):
    price_effect: float
    marketing_effect: float
    staffing_effect: float


class SimulateResponse(BaseModel):
    baseline_forecast: list[ForecastPoint]
    adjusted_forecast: list[AdjustedForecastPoint]
    kpi_deltas: KpiDeltas
    lever_effects: LeverEffects
    explanation: str


class OptimizeRequest(BaseModel):
    store_id: str
    mode: str = Field(pattern="^(single_lever|multi_lever|budget_allocation)$")
    lever: Optional[str] = None
    range_min: Optional[float] = None
    range_max: Optional[float] = None
    total_budget: Optional[float] = None
    channels: Optional[list[str]] = None
    channel_params: Optional[dict[str, Any]] = None
    min_share: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    max_share: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    horizon_days: int = Field(default=30, ge=1, le=90)

    @field_validator("max_share")
    @classmethod
    def shares_consistent(cls, v, info):
        lo = (info.data or {}).get("min_share")
        if v is not None and lo is not None and lo > v:
            raise ValueError("min_share cannot exceed max_share")
        return v


class OptimizeResponse(BaseModel):
    mode: str
    optimal_value: Optional[float] = None
    optimal_profit: Optional[float] = None
    profit_curve: list[dict[str, Any]] = Field(default_factory=list)
    allocations: Optional[dict[str, Any]] = None
    detail: Optional[dict[str, Any]] = None
    explanation: str


class QueryRequest(BaseModel):
    query: str
    store_id: str = "demo_urban_cafe"


class QueryResponse(BaseModel):
    parsed_action: str
    parsed_params: dict[str, Any]
    result: dict[str, Any]
    explanation: str
