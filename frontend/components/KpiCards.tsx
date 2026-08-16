"use client";

import type { LeverEffects } from "@/lib/types";
import { fmtPct } from "@/lib/format";

interface KpiCardsProps {
  revenuePct: number;
  profitPct: number;
  volumePct: number;
  leverEffects: LeverEffects;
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
  return (
    <div className="card flex flex-col gap-1 p-4">
      <span className="text-xs font-medium text-muted">{label}</span>
      <span className={`text-2xl font-bold ${positive ? "text-good" : "text-bad"}`}>
        {fmtPct(valuePct)}
      </span>
      <span className="text-[11px] text-muted">{help}</span>
    </div>
  );
}

export default function KpiCards({ revenuePct, profitPct, volumePct, leverEffects }: KpiCardsProps) {
  return (
    <div className="grid grid-cols-3 gap-3">
      <DeltaCard label="Revenue" valuePct={revenuePct} help="Impact on gross sales" />
      <DeltaCard label="Profit" valuePct={profitPct} help="Impact on net profit" />
      <DeltaCard label="Volume" valuePct={volumePct} help="Change in units sold" />

      <div className="card col-span-3 flex flex-wrap items-center gap-2 p-3 text-xs text-muted">
        <span className="font-semibold text-foreground">Lever breakdown:</span>
        <span className="chip">Price {fmtPct(leverEffects.price_effect)}</span>
        <span className="chip">Marketing {fmtPct(leverEffects.marketing_effect)}</span>
        <span className="chip">Staffing {fmtPct(leverEffects.staffing_effect)}</span>
      </div>
    </div>
  );
}