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

// --- SaaS -------------------------------------------------------------------
export interface User {
  id: number;
  email: string;
  name: string;
  picture: string;
  is_admin?: boolean;
  created_at: string | null;
}

export interface PlanCapabilities {
  optimize: boolean;
  nl_chat: boolean;
  budget_allocation: boolean;
}

export interface SubscriptionFeatures {
  plan: string;
  status: string;
  max_businesses: number | null;
  max_horizon_days: number;
  capabilities: PlanCapabilities;
}

export interface Subscription {
  plan: string;
  status: string;
  price_cents: number;
  trial_end: string | null;
  current_period_end: string | null;
  canceled_at: string | null;
  features: SubscriptionFeatures;
}

export interface Plan {
  id: string;
  name: string;
  price_cents: number;
  tagline: string;
  features: string[];
  max_businesses: number | null;
  max_horizon_days: number;
  capabilities: PlanCapabilities;
}

export interface AuthConfig {
  google_client_id: string;
  dev_mode: boolean;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
  subscription: Subscription | null;
}

export type PaymentMethodKind = "card" | "upi" | "netbanking";

export interface PaymentMethod {
  id: number;
  kind: PaymentMethodKind;
  brand: string;
  last4: string;
  exp_month: number;
  exp_year: number;
  holder: string;
  details: string;
  is_default: boolean;
}

export interface Invoice {
  id: number;
  number: string;
  plan: string;
  amount_cents: number;
  status: string;
  payment_method: string;
  card_last4: string;
  created_at: string;
  period_end: string | null;
}

export interface CardInput {
  number: string;
  exp_month: number;
  exp_year: number;
  cvc: string;
  holder: string;
}

export type SubscribeMethod = "card" | "upi" | "netbanking" | "bank_transfer";

export interface SubscribeParams {
  method: SubscribeMethod;
  card?: CardInput;
  upi?: { vpa: string };
  netbanking?: { bank: string };
}

export interface BankInstructions {
  bank: string;
  account_name: string;
  account_number: string;
  ifsc: string;
  beneficiary_type: string;
  note: string;
  amount_cents: number | null;
  invoice: string | null;
}

export interface BusinessTemplate {
  business_type: string;
  label: string;
  base_price: number;
  base_marketing_spend: number;
  base_staff_count: number;
}

export interface BusinessCreate {
  name: string;
  business_type: string;
  region?: string;
  base_price?: number;
  base_marketing_spend?: number;
  base_staff_count?: number;
}

export interface BusinessWithType extends Business {
  business_type?: string;
}

// --- Admin ------------------------------------------------------------------
export interface AdminKpis {
  total_users: number;
  active_subscriptions: number;
  mrr_cents: number;
}

export interface AdminRecentUser {
  id: number;
  email: string;
  name: string;
  created_at: string;
}

export interface AdminPendingInvoice {
  id: number;
  user_id: number;
  amount_cents: number;
  status: string;
  plan: string;
  number: string;
  created_at: string;
}

export interface AdminDashboardData {
  kpis: AdminKpis;
  recent_users: AdminRecentUser[];
  pending_invoices: AdminPendingInvoice[];
}

export interface AdminUser {
  id: number;
  email: string;
  name: string;
  is_admin: boolean;
  is_active: boolean;
  created_at: string;
}

export interface AdminUserUpdate {
  name?: string;
  email?: string;
  is_admin?: boolean;
  is_active?: boolean;
  password?: string;
}

export interface AdminSubscription {
  id: number;
  user_id: number;
  user_email: string;
  user_name: string;
  plan: string;
  status: string;
  price_cents: number;
  trial_end: string | null;
  current_period_end: string | null;
  created_at: string;
}

export interface AdminSubscriptionUpdate {
  plan?: string;
  status?: string;
  price_cents?: number;
}

export interface AdminPaymentMethod {
  id: number;
  user_id: number;
  user_email: string;
  kind: string;
  brand: string;
  last4: string;
  holder: string;
  details: string;
  is_default: boolean;
}

export interface AdminBusiness {
  id: number;
  store_id: string;
  name: string;
  owner_id: number;
  owner_email: string;
  region: string;
  business_type: string;
  base_price: number;
  base_marketing_spend: number;
  base_staff_count: number;
  created_at: string;
}

export interface AdminBusinessCreate {
  owner_id: number;
  name: string;
  store_id: string;
  business_type: string;
  region: string;
  base_price: number;
  base_marketing_spend: number;
  base_staff_count: number;
}

export interface GlobalSettings {
  stripe_key: string;
  payu_key: string;
  starter_price_cents: number;
  pro_price_cents: number;
  business_price_cents: number;
}

export interface GlobalSettingsUpdate {
  stripe_key?: string;
  payu_key?: string;
  starter_price_cents?: number;
  pro_price_cents?: number;
  business_price_cents?: number;
}