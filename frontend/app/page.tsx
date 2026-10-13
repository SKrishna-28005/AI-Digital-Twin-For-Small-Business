"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtMoney } from "@/lib/format";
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
  const router = useRouter();
  const { user, loading: authLoading, isActive, subscription } = useAuth();

  useEffect(() => {
    if (authLoading) return;
    if (!user) {
      router.replace("/login");
      return;
    }
    if (subscription?.status === "pending") {
      router.replace("/billing");
      return;
    }
    if (!isActive) {
      router.replace("/pricing");
    }
  }, [authLoading, user, isActive, subscription?.status, router]);

  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [business, setBusiness] = useState<Business | null>(null);
  const [apiStatus, setApiStatus] = useState<"ok" | "down" | "checking">("checking");

  const [baseline, setBaseline] = useState<ForecastResponse | null>(null);
  const [sim, setSim] = useState<SimulateResponse | null>(null);
  const [opt, setOpt] = useState<OptimizeResponse | null>(null);

  const [simLoading, setSimLoading] = useState(false);
  const [optLoading, setOptLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [price, setPrice] = useState(0);
  const [marketing, setMarketing] = useState<number | null>(null);
  const [staff, setStaff] = useState<number | null>(null);

  const loadForecast = useCallback(async (storeId: string) => {
    const fc = await api.forecast(storeId, 30);
    setBaseline(fc);
  }, []);

  useEffect(() => {
    if (authLoading || !user || !isActive) return;
    let cancelled = false;
    (async () => {
      try {
        await api.health();
        if (!cancelled) setApiStatus("ok");
        const list = await api.businesses();
        if (cancelled) return;
        setBusinesses(list);
        const defaultBiz =
          list.find((b) => b.business_id === "demo_online_d2c" || b.name === "Sub. D2C" || b.name.toLowerCase().includes("d2c")) ??
          list[0];
        setBusiness(defaultBiz ?? null);
        if (defaultBiz) {
          setPrice(0);
          setMarketing(defaultBiz.base_marketing_spend);
          setStaff(defaultBiz.base_staff_count);
          await loadForecast(defaultBiz.business_id);
        }
      } catch {
        if (!cancelled) setApiStatus("down");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [authLoading, user, isActive, loadForecast]);

  const selectBusiness = async (businessId: string) => {
    const b = businesses.find((x) => x.business_id === businessId) ?? null;
    setBusiness(b);
    setPrice(0);
    setMarketing(b?.base_marketing_spend ?? null);
    setStaff(b?.base_staff_count ?? null);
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

      // Automatically sync optimized levers to sliders and simulate decision on chart
      if (mode === "single_lever" && extra?.lever === "price" && res.optimal_value != null) {
        const optPrice = Math.round(res.optimal_value);
        setPrice(optPrice);
        await handleSimulate({
          store_id: business.business_id,
          price_change_pct: res.optimal_value,
          marketing_spend: marketing ?? business.base_marketing_spend,
          staff_count: staff ?? business.base_staff_count,
          horizon_days: 30,
        });
      } else if (mode === "single_lever" && extra?.lever === "marketing" && res.optimal_value != null) {
        const optMkt = Math.round(res.optimal_value);
        setMarketing(optMkt);
        await handleSimulate({
          store_id: business.business_id,
          price_change_pct: price,
          marketing_spend: optMkt,
          staff_count: staff ?? business.base_staff_count,
          horizon_days: 30,
        });
      } else if (mode === "single_lever" && extra?.lever === "staffing" && res.optimal_value != null) {
        const optStaff = Math.round(res.optimal_value);
        setStaff(optStaff);
        await handleSimulate({
          store_id: business.business_id,
          price_change_pct: price,
          marketing_spend: marketing ?? business.base_marketing_spend,
          staff_count: optStaff,
          horizon_days: 30,
        });
      } else if (mode === "multi_lever" && res.detail) {
        const d = res.detail;
        const optPrice = typeof d.optimal_price_change_pct === "number" ? Math.round(d.optimal_price_change_pct) : price;
        const optMkt = typeof d.optimal_marketing_spend === "number" ? Math.round(d.optimal_marketing_spend) : (marketing ?? business.base_marketing_spend);
        const optStaff = typeof d.optimal_staff_count === "number" ? Math.round(d.optimal_staff_count) : (staff ?? business.base_staff_count);
        setPrice(optPrice);
        setMarketing(optMkt);
        setStaff(optStaff);
        await handleSimulate({
          store_id: business.business_id,
          price_change_pct: typeof d.optimal_price_change_pct === "number" ? d.optimal_price_change_pct : optPrice,
          marketing_spend: optMkt,
          staff_count: optStaff,
          horizon_days: 30,
        });
      }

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
      const levers = (res.parsed_params as Record<string, unknown>)?.levers as Record<string, unknown> | undefined;
      if (typeof levers?.price_change_pct === "number") setPrice(Math.round(levers.price_change_pct));
      if (typeof levers?.marketing_spend === "number") setMarketing(Math.round(levers.marketing_spend));
      if (typeof levers?.staff_count === "number") setStaff(Math.round(levers.staff_count));
    } else if (action === "optimize") {
      const optRes = result as unknown as OptimizeResponse;
      setOpt(optRes);
      if (optRes.detail) {
        const d = optRes.detail;
        if (typeof d.optimal_price_change_pct === "number") setPrice(Math.round(d.optimal_price_change_pct));
        if (typeof d.optimal_marketing_spend === "number") setMarketing(Math.round(d.optimal_marketing_spend));
        if (typeof d.optimal_staff_count === "number") setStaff(Math.round(d.optimal_staff_count));
      } else if (typeof optRes.optimal_value === "number") {
        setPrice(Math.round(optRes.optimal_value));
      }
      if ((result as Record<string, unknown>).simulation) {
        setSim((result as Record<string, unknown>).simulation as SimulateResponse);
      }
    }

    return { action, explanation: res.explanation };
  };

  if (authLoading || !user || !isActive) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-muted">
        Loading your workspace…
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col">
      <TopBar
        businesses={businesses}
        business={business}
        onSelect={selectBusiness}
        apiStatus={apiStatus}
      />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 pb-12 pt-6">
        <section className="animate-in mb-6 flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="chip mb-3">Digital Twin · What-if analysis</span>
            <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">
              {business?.name ?? "Your business"}{" "}
              <span className="text-muted">decision cockpit</span>
            </h2>
            <p className="mt-1.5 max-w-2xl text-sm text-muted">
              Forecast daily demand, then test price, marketing and staffing changes
              before you commit a single rupee.
            </p>
          </div>
          {business && (
            <div className="flex flex-wrap gap-2">
              <span className="chip">Price {fmtMoney(business.base_price)}</span>
              <span className="chip">Marketing {fmtMoney(business.base_marketing_spend)}/day</span>
              <span className="chip">Staff {business.base_staff_count}</span>
            </div>
          )}
        </section>

        {error && (
          <div
            className="mb-4 rounded-lg border px-4 py-2.5 text-sm"
            style={{ background: "var(--bad-soft)", color: "var(--bad)", borderColor: "rgba(248,113,113,0.25)" }}
          >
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
                <span>— position your forecast, or ask a question in chat</span>
              </div>
            )}

            <div className="card card-hover p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-semibold">
                  {business?.name ?? "Loading…"} — daily baseline forecast
                </h3>
                {sim && <span className="chip">after decision</span>}
              </div>
              {baseline ? (
                <ForecastChart baseline={baseline.forecast} adjusted={sim?.adjusted_forecast ?? null} />
              ) : (
                <div className="grid gap-2 py-6">
                  <div className="skeleton h-4 w-40" />
                  <div className="skeleton h-48 w-full" />
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
              <LeverPanel
                key={business?.business_id ?? "none"}
                business={business}
                loading={simLoading}
                onSimulate={handleSimulate}
                price={price}
                marketing={marketing}
                staff={staff}
                onPriceChange={setPrice}
                onMarketingChange={setMarketing}
                onStaffChange={setStaff}
                onReset={() => {
                  setPrice(0);
                  setMarketing(business?.base_marketing_spend ?? null);
                  setStaff(business?.base_staff_count ?? null);
                  setSim(null);
                }}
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
      </main>
    </div>
  );
}