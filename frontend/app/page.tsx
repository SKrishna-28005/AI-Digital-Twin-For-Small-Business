"use client";

import { useCallback, useEffect, useState } from "react";

import { api } from "@/lib/api";
import type {
  Business,
  ForecastResponse,
  OptimizeResponse,
  SimulateParams,
  SimulateResponse,
} from "@/lib/types";

import ChatPanel from "@/components/ChatPanel";
import ForecastChart from "@/components/ForecastChart";
import KpiCards from "@/components/KpiCards";
import LeverPanel from "@/components/LeverPanel";
import OptimizePanel from "@/components/OptimizePanel";
import TopBar from "@/components/TopBar";

export default function Home() {
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [business, setBusiness] = useState<Business | null>(null);
  const [apiStatus, setApiStatus] = useState<"ok" | "down" | "checking">("checking");

  const [baseline, setBaseline] = useState<ForecastResponse | null>(null);
  const [sim, setSim] = useState<SimulateResponse | null>(null);
  const [opt, setOpt] = useState<OptimizeResponse | null>(null);

  const [simLoading, setSimLoading] = useState(false);
  const [optLoading, setOptLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadForecast = useCallback(async (storeId: string) => {
    const fc = await api.forecast(storeId, 30);
    setBaseline(fc);
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await api.health();
        if (!cancelled) setApiStatus("ok");
        const list = await api.businesses();
        if (cancelled) return;
        setBusinesses(list);
        const first = list[0];
        setBusiness(first ?? null);
        if (first) await loadForecast(first.business_id);
      } catch {
        if (!cancelled) setApiStatus("down");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadForecast]);

  const selectBusiness = async (businessId: string) => {
    const b = businesses.find((x) => x.business_id === businessId) ?? null;
    setBusiness(b);
    setSim(null);
    setOpt(null);
    setError(null);
    if (b) {
      try {
        await loadForecast(b.business_id);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load forecast");
      }
    }
  };

  const handleSimulate = async (params: SimulateParams) => {
    setSimLoading(true);
    setError(null);
    try {
      const res = await api.simulate(params);
      setSim(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed");
    } finally {
      setSimLoading(false);
    }
  };

  const handleOptimize = async (
    mode: string,
    extra?: Record<string, unknown>,
  ): Promise<OptimizeResponse | null> => {
    if (!business) return null;
    setOptLoading(true);
    setError(null);
    try {
      const res = await api.optimize({
        store_id: business.business_id,
        mode,
        ...extra,
      });
      setOpt(res);
      return res;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Optimization failed");
      return null;
    } finally {
      setOptLoading(false);
    }
  };

  const handleChat = async (query: string) => {
    if (!business) throw new Error("No business selected");
    const res = await api.query(query, business.business_id);
    const action = res.parsed_action;
    const result = res.result as Record<string, unknown>;

    if (action === "forecast" && Array.isArray(result.forecast)) {
      setBaseline({
        store_id: String(result.store_id ?? business.business_id),
        model: "xgboost",
        horizon_days: Number(result.horizon_days ?? 30),
        forecast: result.forecast as ForecastResponse["forecast"],
      });
      setSim(null);
    } else if (action === "simulate") {
      setSim(result as unknown as SimulateResponse);
    } else if (action === "optimize") {
      setOpt(result as unknown as OptimizeResponse);
    }

    return { action, explanation: res.explanation };
  };

  return (
    <div className="mx-auto max-w-7xl px-4 pb-10">
      <TopBar
        businesses={businesses}
        business={business}
        onSelect={selectBusiness}
        apiStatus={apiStatus}
      />

      {error && (
        <div className="mb-4 rounded-lg bg-bad-soft px-4 py-2.5 text-sm text-bad">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[380px_1fr]">
        <div className="flex flex-col gap-4">
          <ChatPanel businessId={business?.business_id ?? "your store"} onSend={handleChat} />
        </div>

        <div className="flex flex-col gap-4">
          {sim ? (
            <KpiCards
              revenuePct={sim.kpi_deltas.revenue_change_pct}
              profitPct={sim.kpi_deltas.profit_change_pct}
              volumePct={sim.kpi_deltas.volume_change_pct}
              leverEffects={sim.lever_effects}
            />
          ) : (
            <div className="card flex flex-wrap items-center gap-2 p-3 text-xs text-muted">
              <span className="font-semibold text-foreground">Tune the levers and hit Simulate</span>
              <span className="chip">Revenue</span>
              <span className="chip">Profit</span>
              <span className="chip">Volume — position your forecast, or ask a question in chat</span>
            </div>
          )}

          <div className="card p-5">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-semibold">
                {business?.name ?? "Loading…"} — daily baseline forecast
              </h3>
              {sim && <span className="chip">after decision</span>}
            </div>
            {baseline ? (
              <ForecastChart baseline={baseline.forecast} adjusted={sim?.adjusted_forecast ?? null} />
            ) : (
              <p className="text-sm text-muted">Loading forecast…</p>
            )}
          </div>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
            <LeverPanel
              key={business?.business_id ?? "none"}
              business={business}
              loading={simLoading}
              onSimulate={handleSimulate}
            />
            <OptimizePanel
              businessId={business?.business_id ?? "your store"}
              onOptimize={handleOptimize}
              result={opt}
              loading={optLoading}
            />
          </div>
        </div>
      </div>
    </div>
  );
}