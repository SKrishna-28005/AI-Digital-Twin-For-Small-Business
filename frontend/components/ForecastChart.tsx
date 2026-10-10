"use client";

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { AdjustedForecastPoint, ForecastPoint } from "@/lib/types";

const fmtMoney = (v: number) => `$${Math.round(v).toLocaleString()}`;

function fmtDay(date: string): string {
  return new Date(date + "T00:00:00").toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
  });
}

const NAME_MAP: Record<string, string> = {
  baseline_sales: "Baseline forecast",
  adjusted_sales: "After decision",
  lower_bound: "Confidence band",
  upper_bound: "Confidence band",
};

interface ForecastChartProps {
  baseline: ForecastPoint[];
  adjusted?: AdjustedForecastPoint[] | null;
}

export default function ForecastChart({ baseline, adjusted }: ForecastChartProps) {
  const data = baseline.map((p, i) => ({
    label: fmtDay(p.date),
    date: p.date,
    baseline_sales: Math.round(p.predicted_sales),
    lower_bound: Math.round(p.lower_bound),
    upper_bound: Math.round(p.upper_bound),
    adjusted_sales: adjusted?.[i] ? Math.round(adjusted[i].adjusted_sales) : null,
  }));

  const hasAdjusted = data.some((d) => d.adjusted_sales != null);

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={data} margin={{ top: 5, right: 10, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="band" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6e9bff" stopOpacity={0.22} />
              <stop offset="95%" stopColor="#6e9bff" stopOpacity={0.01} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.07)" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 11, fill: "#8b929c" }}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#8b929c" }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v: number) => fmtMoney(v)}
          />
          <Tooltip
            formatter={(value, name) => {
              const label = NAME_MAP[name ?? ""] ?? name ?? "";
              if (value == null || typeof value !== "number") {
                return ["—", label];
              }
              return [fmtMoney(value), label];
            }}
            contentStyle={{
              borderRadius: 8,
              border: "1px solid rgba(255,255,255,0.12)",
              background: "rgba(19,20,23,0.96)",
              color: "#ededf0",
              fontSize: 12,
              boxShadow: "0 12px 28px -16px rgba(0,0,0,0.9)",
            }}
            itemStyle={{ color: "#ededf0" }}
            labelStyle={{ color: "#8b929c", marginBottom: 4 }}
          />
          <Legend wrapperStyle={{ fontSize: 12, color: "#8b929c", paddingTop: 8 }} />
          <Area type="monotone" dataKey="lower_bound" stroke="none" fill="none" />
          <Area type="monotone" dataKey="upper_bound" stroke="none" fill="url(#band)" />
          <Line
            type="monotone"
            dataKey="baseline_sales"
            stroke="#6e9bff"
            strokeWidth={2.5}
            dot={false}
            activeDot={{ r: 4, fill: "#6e9bff", stroke: "#0b0c0e", strokeWidth: 2 }}
          />
          {hasAdjusted && (
            <Line
              type="monotone"
              dataKey="adjusted_sales"
              stroke="#4ade80"
              strokeWidth={2.5}
              dot={false}
              activeDot={{ r: 4, fill: "#4ade80", stroke: "#0b0c0e", strokeWidth: 2 }}
            />
          )}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
