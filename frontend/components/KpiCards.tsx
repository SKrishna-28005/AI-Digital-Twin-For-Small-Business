"use client";

import type { LeverEffects } from "@/lib/types";
import { fmtPct } from "@/lib/format";

interface KpiCardsProps {
  revenuePct: number;
  profitPct: number;
  volumePct: number;
  leverEffects: LeverEffects;
}

function TrendArrow({ positive }: { positive: boolean }) {
  return (
    <svg viewBox="0 0 24 24" className={`h-3.5 w-3.5 ${positive ? "" : "rotate-180"}`} fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 17l6-6 4 4 7-7" />
      <path d="M21 8h-5M21 8v5" />
    </svg>
  );
}

function DeltaCard({
  label,
  valuePct,
  help,
}: {
  label: string;
  valuePct: number;
  help: string;
}) {
  const positive = valuePct >= 0;
  const color = positive ? "var(--good)" : "var(--bad)";
  const soft = positive ? "var(--good-soft)" : "var(--bad-soft)";
  return (
    <div className="card card-hover animate-in p-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-muted">{label}</span>
        <span
          className="flex h-6 w-6 items-center justify-center rounded-lg"
          style={{ background: soft, color }}
        >
          <TrendArrow positive={positive} />
        </span>
      </div>
      <div className="mt-2 tnum text-2xl font-semibold tracking-tight" style={{ color }}>
        {fmtPct(valuePct)}
      </div>
      <span className="text-[11px] text-muted">{help}</span>
    </div>
  );
}

export default function KpiCards({ revenuePct, profitPct, volumePct, leverEffects }: KpiCardsProps) {
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
      <DeltaCard label="Revenue" valuePct={revenuePct} help="Impact on gross sales" />
      <DeltaCard label="Profit" valuePct={profitPct} help="Impact on net profit" />
      <DeltaCard label="Volume" valuePct={volumePct} help="Change in units sold" />

      <div className="card col-span-1 flex flex-wrap items-center gap-2 p-3 text-xs text-muted sm:col-span-3">
        <span className="font-semibold text-foreground">Lever breakdown</span>
        <span className="chip">Price {fmtPct(leverEffects.price_effect)}</span>
        <span className="chip">Marketing {fmtPct(leverEffects.marketing_effect)}</span>
        <span className="chip">Staffing {fmtPct(leverEffects.staffing_effect)}</span>
      </div>
    </div>
  );
}
