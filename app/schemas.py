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
    store_id: str = "demo_online_d2c"


class QueryResponse(BaseModel):
    parsed_action: str
    parsed_params: dict[str, Any]
    result: dict[str, Any]
    explanation: str


# --- SaaS: auth --------------------------------------------------------------
class GoogleLoginRequest(BaseModel):
    credential: str


class GoogleAccessTokenRequest(BaseModel):
    access_token: str


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)
    name: Optional[str] = Field(default=None, max_length=200)

    @field_validator("email")
    @classmethod
    def valid_email(cls, v: str) -> str:
        v = v.strip().lower()
        local, _, domain = v.partition("@")
        if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
            raise ValueError("Enter a valid email address.")
        return v


class PasswordLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class DevLoginRequest(BaseModel):
    email: str = "owner@demo.test"
    name: Optional[str] = None


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    picture: str
    is_admin: bool = False
    created_at: Optional[str] = None


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    subscription: Optional[dict[str, Any]] = None


class MeResponse(BaseModel):
    user: UserOut
    subscription: Optional[dict[str, Any]] = None


# --- SaaS: billing -----------------------------------------------------------
class CardInput(BaseModel):
    number: str
    exp_month: int = Field(ge=1, le=12)
    exp_year: int = Field(ge=2024, le=2100)
    cvc: str = Field(min_length=3, max_length=4)
    holder: str = ""


class UpiInput(BaseModel):
    vpa: str = Field(min_length=5, max_length=200)

    @field_validator("vpa")
    @classmethod
    def looks_like_vpa(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v:
            raise ValueError("UPI ID must look like name@bankhandle")
        return v


class NetbankingInput(BaseModel):
    bank: str = Field(min_length=1, max_length=80)


class SubscribeRequest(BaseModel):
    plan: str = Field(pattern="^(starter|pro|business)$")
    method: str = Field(default="card", pattern="^(card|upi|netbanking|bank_transfer)$")
    card: Optional[CardInput] = None
    upi: Optional[UpiInput] = None
    netbanking: Optional[NetbankingInput] = None


class PaymentMethodOut(BaseModel):
    id: int
    kind: str = "card"
    brand: str
    last4: str
    exp_month: int
    exp_year: int
    holder: str
    details: str = ""
    is_default: bool


# --- SaaS: businesses --------------------------------------------------------
class BusinessCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    business_type: str = "generic"
    region: str = ""
    base_price: Optional[float] = Field(default=None, gt=0)
    base_marketing_spend: Optional[float] = Field(default=None, ge=0)
    base_staff_count: Optional[int] = Field(default=None, ge=1)
