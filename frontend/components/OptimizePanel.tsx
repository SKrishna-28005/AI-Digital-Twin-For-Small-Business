"use client";

import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { OptimizeResponse } from "@/lib/types";
import { fmtMoney, fmtPct } from "@/lib/format";

type Mode = "single_lever" | "multi_lever" | "budget_allocation";

interface OptimizePanelProps {
  businessId: string;
  onOptimize: (mode: Mode, extra?: Record<string, unknown>) => Promise<OptimizeResponse | null>;
  result: OptimizeResponse | null;
  loading: boolean;
}

export default function OptimizePanel({ businessId, onOptimize, result, loading }: OptimizePanelProps) {
  const [activeMode, setActiveMode] = useState<Mode | null>(null);
  const [budgetAmount, setBudgetAmount] = useState(1000);
  const [budgetChannels, setBudgetChannels] = useState<string[]>([
    "social_media",
    "search_ads",
    "local_print",
  ]);
  const [maxShare, setMaxShare] = useState(60);

  const run = (mode: Mode, extra?: Record<string, unknown>) => {
    setActiveMode(mode);
    void onOptimize(mode, extra);
  };

  const toggleChannel = (ch: string) => {
    setBudgetChannels((prev) =>
      prev.includes(ch) ? prev.filter((c) => c !== ch) : [...prev, ch],
    );
  };

  const runBudget = () => {
    if (budgetChannels.length === 0) return;
    run("budget_allocation", {
      total_budget: budgetAmount,
      channels: budgetChannels,
      max_share: maxShare / 100,
    });
  };

  return (
    <div className="card flex flex-col gap-4 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-accent-soft text-accent">
            <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1" />
              <circle cx="12" cy="12" r="3.2" />
            </svg>
          </span>
          <h3 className="text-sm font-semibold">What should I do next?</h3>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => run("single_lever", { lever: "price" })}
            disabled={loading}
            className="btn btn-outline py-1.5 text-xs"
          >
            Optimize price
          </button>
          <button
            onClick={() => run("multi_lever")}
            disabled={loading}
            className="btn btn-outline py-1.5 text-xs"
          >
            Recommend full mix
          </button>
        </div>
      </div>

      <div className="flex flex-wrap items-end gap-3 rounded-lg border border-border bg-surface-2/60 p-3">
        <label className="flex flex-col gap-1 text-xs text-muted">
          Budget ($)
          <input
            type="number"
            min={0}
            step={100}
            value={budgetAmount}
            onChange={(e) => setBudgetAmount(Math.max(0, Number(e.target.value)))}
            className="input w-28 py-1.5"
          />
        </label>
        <div className="flex flex-col gap-1 text-xs text-muted">
          Channels
          <div className="flex flex-wrap gap-2">
            {["social_media", "search_ads", "local_print"].map((ch) => (
              <label key={ch} className="flex cursor-pointer items-center gap-1 text-xs text-foreground">
                <input
                  type="checkbox"
                  checked={budgetChannels.includes(ch)}
                  onChange={() => toggleChannel(ch)}
                />
                {ch.replace("_", " ")}
              </label>
            ))}
          </div>
        </div>
        <label className="flex min-w-40 flex-1 flex-col gap-1.5 text-xs text-muted">
          Max share per channel ({maxShare}%)
          <input
            type="range"
            min={10}
            max={100}
            step={5}
            value={maxShare}
            onChange={(e) => setMaxShare(Number(e.target.value))}
          />
        </label>
        <button
          onClick={runBudget}
          disabled={loading || budgetChannels.length === 0}
          className="btn btn-primary py-1.5 text-xs"
        >
          Allocate budget
        </button>
      </div>

      {!result && !loading && (
        <p className="text-sm text-muted">
          Let the optimizer scan the decision space for {businessId}.
        </p>
      )}

      {loading && (
        <p className="flex items-center gap-2 text-sm text-muted">
          <span className="status-dot h-1.5 w-1.5 rounded-full bg-accent" />
          Optimizing…
        </p>
      )}

      {result && !loading && (
        <div className="animate-in space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm font-medium text-foreground">{result.explanation}</p>
            <span
              className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold"
              style={{ background: "var(--good-soft)", color: "var(--good)" }}
            >
              <svg className="h-3 w-3" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
              </svg>
              Applied to sliders
            </span>
          </div>

          {activeMode === "single_lever" && result.profit_curve.length > 0 && (
            <ProfitCurve result={result} />
          )}

          {activeMode === "multi_lever" && result.detail && (
            <div className="grid grid-cols-2 gap-2 text-sm">
              <SummaryLine label="Price change" value={fmtPct(result.detail.optimal_price_change_pct as number)} />
              <SummaryLine label="Marketing spend" value={fmtMoney(result.detail.optimal_marketing_spend as number)} />
              <SummaryLine label="Staff count" value={`${result.detail.optimal_staff_count}`} />
              <SummaryLine label="Projected profit" value={fmtMoney(result.optimal_profit ?? 0)} />
            </div>
          )}

          {activeMode === "budget_allocation" && result.allocations && (
            <div className="grid grid-cols-1 gap-1.5 text-sm sm:grid-cols-2">
              {Object.entries(result.allocations).map(([channel, value]) => (
                <SummaryLine key={channel} label={channel} value={fmtMoney(Number(value))} />
              ))}
              {result.detail && (
                <SummaryLine
                  label="Projected lift"
                  value={fmtPct(Number(result.detail.projected_lift_pct))}
                />
              )}
              {result.detail?.solver != null && (
                <SummaryLine
                  label="Solver"
                  value={String(result.detail.solver)}
                />
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SummaryLine({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between rounded-lg border border-border bg-surface-2/60 px-3 py-2">
      <span className="text-xs capitalize text-muted">{label.replace(/_/g, " ")}</span>
      <span className="text-sm font-semibold">{value}</span>
    </div>
  );
}

function ProfitCurve({ result }: { result: OptimizeResponse }) {
  const data = result.profit_curve.map((p) => ({
    name: typeof p.value === "number" && p.value % 1 !== 0 ? String(p.value) : p.value,
    profit: Math.round(p.profit),
  }));
  const lever = typeof result.detail?.lever === "string" ? result.detail.lever : "price";
  const xLabel =
    lever === "marketing"
      ? "Marketing spend ($)"
      : lever === "staffing"
        ? "Staff count"
        : "Price change (%)";
  return (
    <div className="h-48 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 5, right: 10, bottom: 0, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.07)" vertical={false} />
          <XAxis
            dataKey="name"
            tick={{ fontSize: 11, fill: "#8b929c" }}
            tickLine={false}
            axisLine={false}
            label={{ value: xLabel, position: "insideBottom", offset: -2, style: { fontSize: 11, fill: "#8b929c" } }}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#8b929c" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v: number) => fmtMoney(v)}
          />
          <Tooltip
            formatter={(value) => {
              if (value == null || typeof value !== "number") return ["—", "Profit"];
              return [fmtMoney(value), "Profit"];
            }}
            contentStyle={{
              borderRadius: 8,
              border: "1px solid rgba(255,255,255,0.12)",
              background: "rgba(19,20,23,0.96)",
              color: "#ededf0",
              fontSize: 12,
            }}
            itemStyle={{ color: "#ededf0" }}
            cursor={{ fill: "rgba(255,255,255,0.06)" }}
          />
          <Bar dataKey="profit" fill="#6e9bff" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
