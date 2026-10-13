import { getToken } from "@/lib/session";
import type {
  AdminBusiness,
  AdminBusinessCreate,
  AdminDashboardData,
  AdminPaymentMethod,
  AdminSubscription,
  AdminSubscriptionUpdate,
  AdminUser,
  AdminUserUpdate,
  AuthConfig,
  AuthResponse,
  BankInstructions,
  Business,
  BusinessCreate,
  BusinessTemplate,
  CardInput,
  ForecastResponse,
  GlobalSettings,
  GlobalSettingsUpdate,
  Invoice,
  OptimizeResponse,
  PaymentMethod,
  Plan,
  QueryResponse,
  SimulateParams,
  SimulateResponse,
  SubscribeParams,
  Subscription,
  User,
} from "@/lib/types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getToken();
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = (await res.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) detail = "Please check the values you entered.";
    } catch {
      // non-JSON error body; keep HTTP status message
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; version: string }>("/api/health"),

  // auth
  authConfig: () => request<AuthConfig>("/api/auth/config"),
  googleLogin: (credential: string) =>
    request<AuthResponse>("/api/auth/google", {
      method: "POST",
      body: JSON.stringify({ credential }),
    }),
  googleAccessLogin: (accessToken: string) =>
    request<AuthResponse>("/api/auth/google/access-token", {
      method: "POST",
      body: JSON.stringify({ access_token: accessToken }),
    }),
  register: (email: string, password: string, name?: string) =>
    request<AuthResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, name: name || null }),
    }),
  passwordLogin: (email: string, password: string) =>
    request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  devLogin: (email?: string, name?: string) =>
    request<AuthResponse>("/api/auth/dev-login", {
      method: "POST",
      body: JSON.stringify({ email, name }),
    }),
  me: () => request<{ user: User; subscription: Subscription | null }>("/api/auth/me"),

  // billing
  plans: () => request<Plan[]>("/api/billing/plans"),
  subscription: () => request<Subscription>("/api/billing/subscription"),
  subscribe: (plan: string, params: SubscribeParams) =>
    request<Subscription>("/api/billing/subscribe", {
      method: "POST",
      body: JSON.stringify({ plan, ...params }),
    }),
  cancelSubscription: () =>
    request<Subscription>("/api/billing/cancel", { method: "POST" }),
  bankInstructions: () => request<BankInstructions>("/api/billing/transfer-instructions"),
  verifyTransfer: (invoiceId: number) =>
    request<Subscription>(`/api/billing/transfer/${invoiceId}/verify`, { method: "POST" }),
  paymentMethods: () => request<PaymentMethod[]>("/api/billing/payment-methods"),
  addPaymentMethod: (card: CardInput) =>
    request<PaymentMethod>("/api/billing/payment-methods", {
      method: "POST",
      body: JSON.stringify(card),
    }),
  setDefaultPaymentMethod: (id: number) =>
    request<PaymentMethod>(`/api/billing/payment-methods/${id}/default`, { method: "POST" }),
  deletePaymentMethod: (id: number) =>
    request<{ ok: boolean }>(`/api/billing/payment-methods/${id}`, { method: "DELETE" }),
  invoices: () => request<Invoice[]>("/api/billing/invoices"),

  // businesses (tenant-scoped)
  businesses: () => request<Business[]>("/api/businesses"),
  businessTemplates: () => request<BusinessTemplate[]>("/api/businesses/templates"),
  createBusiness: (body: BusinessCreate) =>
    request<Business>("/api/businesses", { method: "POST", body: JSON.stringify(body) }),
  deleteBusiness: (storeId: string) =>
    request<{ ok: boolean }>(`/api/businesses/${encodeURIComponent(storeId)}`, {
      method: "DELETE",
    }),

  // decision engines
  forecast: (storeId: string, horizonDays = 30) =>
    request<ForecastResponse>(
      `/api/forecast/${encodeURIComponent(storeId)}?horizon_days=${horizonDays}`,
    ),
  simulate: (params: SimulateParams) =>
    request<SimulateResponse>("/api/simulate", {
      method: "POST",
      body: JSON.stringify(params),
    }),
  optimize: (body: Record<string, unknown>) =>
    request<OptimizeResponse>("/api/optimize", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  query: (query: string, storeId: string) =>
    request<QueryResponse>("/api/query", {
      method: "POST",
      body: JSON.stringify({ query, store_id: storeId }),
    }),
};

export const adminApi = {
  // Dashboard
  dashboard: () => request<AdminDashboardData>("/api/admin/dashboard"),
  verifyInvoice: (id: number) =>
    request<void>(`/api/admin/verify-invoice/${id}`, { method: "POST" }),

  // Users
  users: () => request<AdminUser[]>("/api/admin/users"),
  updateUser: (id: number, data: AdminUserUpdate) =>
    request<void>(`/api/admin/users/${id}`, { method: "PUT", body: JSON.stringify(data) }),

  // Settings (Global API keys & Prices)
  settings: () => request<GlobalSettings>("/api/admin/settings"),
  updateSettings: (data: GlobalSettingsUpdate) =>
    request<void>("/api/admin/settings", { method: "PUT", body: JSON.stringify(data) }),

  // Subscriptions
  subscriptions: () => request<AdminSubscription[]>("/api/admin/subscriptions"),
  updateSubscription: (id: number, data: AdminSubscriptionUpdate) =>
    request<void>(`/api/admin/subscriptions/${id}`, { method: "PUT", body: JSON.stringify(data) }),

  // Payment Methods
  paymentMethods: () => request<AdminPaymentMethod[]>("/api/admin/payment-methods"),
  updatePaymentMethod: (id: number, data: Partial<AdminPaymentMethod>) =>
    request<void>(`/api/admin/payment-methods/${id}`, { method: "PUT", body: JSON.stringify(data) }),

  // Businesses
  businesses: () => request<AdminBusiness[]>("/api/admin/businesses"),
  createBusiness: (data: AdminBusinessCreate) =>
    request<{ ok: boolean; id: number }>("/api/admin/businesses", { method: "POST", body: JSON.stringify(data) }),
  updateBusiness: (id: number, data: Partial<AdminBusiness>) =>
    request<void>(`/api/admin/businesses/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteBusiness: (id: number) =>
    request<void>(`/api/admin/businesses/${id}`, { method: "DELETE" }),
};
