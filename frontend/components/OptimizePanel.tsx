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

  const run = (mode: Mode, extra?: Record<string, unknown>) => {
    setActiveMode(mode);
    void onOptimize(mode, extra);
  };

  return (
    <div className="card p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">What should I do next?</h3>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => run("single_lever", { lever: "price" })}
            disabled={loading}
            className="rounded-lg border border-accent px-3 py-1.5 text-xs font-semibold text-accent transition hover:bg-accent-soft disabled:opacity-50"
          >
            Optimize price
          </button>
          <button
            onClick={() => run("multi_lever")}
            disabled={loading}
            className="rounded-lg border border-accent px-3 py-1.5 text-xs font-semibold text-accent transition hover:bg-accent-soft disabled:opacity-50"
          >
            Recommend full mix
          </button>
          <button
            onClick={() => run("budget_allocation", { total_budget: 1000 })}
            disabled={loading}
            className="rounded-lg border border-accent px-3 py-1.5 text-xs font-semibold text-accent transition hover:bg-accent-soft disabled:opacity-50"
          >
            Allocate $1,000
          </button>
        </div>
      </div>

      {!result && !loading && (
        <p className="text-sm text-muted">
          Let the optimizer scan the decision space for {businessId}.
        </p>
      )}

      {loading && <p className="text-sm text-muted">Optimizing…</p>}

      {result && !loading && (
        <div className="space-y-3">
          <p className="text-sm">{result.explanation}</p>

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
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SummaryLine({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between rounded-lg bg-accent-soft px-3 py-2">
      <span className="text-xs text-muted">{label}</span>
      <span className="text-sm font-semibold">{value}</span>
    </div>
  );
}

function ProfitCurve({ result }: { result: OptimizeResponse }) {
  const data = result.profit_curve.map((p) => ({
    name: typeof p.value === "number" && p.value % 1 !== 0 ? String(p.value) : p.value,
    profit: Math.round(p.profit),
  }));
  return (
    <div className="h-48 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 5, right: 10, bottom: 0, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e4e7ef" vertical={false} />
          <XAxis
            dataKey="name"
            tick={{ fontSize: 11, fill: "#6b7390" }}
            tickLine={false}
            axisLine={false}
            label={{ value: "Price change (%)", position: "insideBottom", offset: -2, style: { fontSize: 11, fill: "#6b7390" } }}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#6b7390" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v: number) => fmtMoney(v)}
          />
          <Tooltip
            formatter={(value) => {
              if (value == null || typeof value !== "number") return ["—", "Profit"];
              return [fmtMoney(value), "Profit"];
            }}
            contentStyle={{ borderRadius: 8, border: "1px solid #e4e7ef", fontSize: 12 }}
          />
          <Bar dataKey="profit" fill="#4f46e5" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}