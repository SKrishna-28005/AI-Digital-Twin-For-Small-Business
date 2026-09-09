"use client";

import { useState } from "react";

import type { Business, SimulateParams } from "@/lib/types";
import { fmtMoney } from "@/lib/format";

interface LeverPanelProps {
  business: Business | null;
  loading: boolean;
  onSimulate: (params: SimulateParams) => void;
  price?: number;
  marketing?: number | null;
  staff?: number | null;
  onPriceChange?: (v: number) => void;
  onMarketingChange?: (v: number) => void;
  onStaffChange?: (v: number) => void;
  onReset?: () => void;
}

export default function LeverPanel({
  business,
  loading,
  onSimulate,
  price: controlledPrice,
  marketing: controlledMarketing,
  staff: controlledStaff,
  onPriceChange,
  onMarketingChange,
  onStaffChange,
  onReset,
}: LeverPanelProps) {
  const [localPrice, setLocalPrice] = useState(0);
  const [localMarketing, setLocalMarketing] = useState<number | null>(
    business?.base_marketing_spend ?? null,
  );
  const [localStaff, setLocalStaff] = useState<number | null>(
    business?.base_staff_count ?? null,
  );

  const price = controlledPrice !== undefined ? controlledPrice : localPrice;
  const setPrice = onPriceChange ?? setLocalPrice;

  const marketing = controlledMarketing !== undefined ? controlledMarketing : localMarketing;
  const setMarketing = onMarketingChange ?? setLocalMarketing;

  const staff = controlledStaff !== undefined ? controlledStaff : localStaff;
  const setStaff = onStaffChange ?? setLocalStaff;

  if (!business) {
    return (
      <div className="card p-5 text-sm text-muted">Select a business to tune decision levers.</div>
    );
  }

  const marketingValue = marketing ?? business.base_marketing_spend;
  const staffValue = staff ?? business.base_staff_count;

  const handleSimulate = () => {
    onSimulate({
      store_id: business.business_id,
      price_change_pct: price,
      marketing_spend: marketingValue,
      staff_count: staffValue,
      horizon_days: 30,
    });
  };

  const handleReset = () => {
    if (onReset) {
      onReset();
    } else {
      setPrice(0);
      setMarketing(business.base_marketing_spend);
      setStaff(business.base_staff_count);
    }
  };

  return (
    <div className="card flex flex-col gap-4 p-5">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold">Decision levers</h3>
        <button
          onClick={handleReset}
          className="text-xs font-medium text-accent hover:underline"
        >
          Reset
        </button>
      </div>

      <SliderRow
        label="Price change"
        value={price}
        display={`${price > 0 ? "+" : ""}${price}%`}
        min={-30}
        max={30}
        step={1}
        onChange={setPrice}
        hint={`Base price ${fmtMoney(business.base_price)}`}
      />

      <SliderRow
        label="Marketing spend"
        value={marketingValue}
        display={fmtMoney(marketingValue)}
        min={0}
        max={Math.max(500, Math.round(business.base_marketing_spend * 3))}
        step={10}
        onChange={setMarketing}
        hint={`Baseline ${fmtMoney(business.base_marketing_spend)}/day`}
      />

      <SliderRow
        label="Staff count"
        value={staffValue}
        display={`${staffValue}`}
        min={1}
        max={Math.max(business.base_staff_count + 4, business.base_staff_count * 2)}
        step={1}
        onChange={setStaff}
        hint={`Baseline ${business.base_staff_count} staff`}
      />

      <button
        onClick={handleSimulate}
        disabled={loading}
        className="rounded-lg bg-accent px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
      >
        {loading ? "Simulating…" : "Simulate decision"}
      </button>
    </div>
  );
}

interface SliderRowProps {
  label: string;
  value: number;
  display: string;
  min: number;
  max: number;
  step: number;
  hint: string;
  onChange: (v: number) => void;
}

function SliderRow({ label, value, display, min, max, step, hint, onChange }: SliderRowProps) {
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-baseline justify-between">
        <span className="text-sm font-medium">{label}</span>
        <span className="text-sm font-semibold text-accent">{display}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="h-2 w-full cursor-pointer accent-indigo-600"
      />
      <span className="text-[11px] text-muted">{hint}</span>
    </div>
  );
}