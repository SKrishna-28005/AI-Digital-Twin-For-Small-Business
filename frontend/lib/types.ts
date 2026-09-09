export interface Business {
  business_id: string;
  name: string;
  region: string;
  base_price: number;
  price_elasticity: number;
  base_marketing_spend: number;
  marketing_max_lift: number;
  marketing_k: number;
  base_staff_count: number;
  staff_productivity: number;
  wage_per_employee: number;
  fixed_costs: number;
}

export interface ForecastPoint {
  date: string;
  predicted_sales: number;
  lower_bound: number;
  upper_bound: number;
}

export interface ForecastResponse {
  store_id: string;
  model: string;
  horizon_days: number;
  forecast: ForecastPoint[];
}

export interface AdjustedForecastPoint {
  date: string;
  adjusted_sales: number;
  adjusted_profit: number;
}

export interface KpiDeltas {
  revenue_change_pct: number;
  profit_change_pct: number;
  volume_change_pct: number;
}

export interface LeverEffects {
  price_effect: number;
  marketing_effect: number;
  staffing_effect: number;
}

export interface SimulateResponse {
  store_id?: string;
  price_change_pct?: number;
  marketing_spend?: number;
  staff_count?: number;
  baseline_forecast: ForecastPoint[];
  adjusted_forecast: AdjustedForecastPoint[];
  kpi_deltas: KpiDeltas;
  lever_effects: LeverEffects;
  explanation: string;
}

export interface ProfitCurvePoint {
  value: number;
  profit: number;
}

export interface OptimizeResponse {
  mode: string;
  optimal_value: number | null;
  optimal_profit: number | null;
  profit_curve: ProfitCurvePoint[];
  allocations: Record<string, number> | null;
  detail: Record<string, unknown> | null;
  explanation: string;
}

export interface SimulateParams {
  store_id: string;
  price_change_pct: number;
  marketing_spend: number | null;
  staff_count: number | null;
  horizon_days: number;
}

export interface QueryResponse {
  parsed_action: string;
  parsed_params: Record<string, unknown>;
  result: Record<string, unknown>;
  explanation: string;
}