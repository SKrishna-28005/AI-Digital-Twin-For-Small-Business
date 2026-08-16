import type {
  Business,
  ForecastResponse,
  OptimizeResponse,
  QueryResponse,
  SimulateParams,
  SimulateResponse,
} from "@/lib/types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = (await res.json()) as { detail?: string };
      detail = typeof body.detail === "string" ? body.detail : detail;
    } catch {
      // non-JSON error body; keep HTTP status message
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; version: string }>("/api/health"),
  businesses: () => request<Business[]>("/api/businesses"),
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