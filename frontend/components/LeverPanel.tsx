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
    <div className="card flex flex-col gap-5 p-5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-accent-soft text-accent">
            <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round">
              <path d="M4 21v-6M4 9V3M12 21v-9M12 6V3M20 21v-3M20 12V3M1 15h6M9 6h6M17 18h6" />
            </svg>
          </span>
          <h3 className="text-sm font-semibold">Decision levers</h3>
        </div>
        <button
          onClick={handleReset}
          className="text-xs font-medium text-accent transition hover:text-white hover:underline"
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

      <button onClick={handleSimulate} disabled={loading} className="btn btn-primary w-full py-3 text-sm">
        {loading ? (
          "Simulating…"
        ) : (
          <>
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M5 12h14M13 6l6 6-6 6" />
            </svg>
            Simulate decision
          </>
        )}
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
    <div className="flex flex-col gap-2">
      <div className="flex items-baseline justify-between">
        <span className="text-sm font-medium">{label}</span>
        <span className="rounded-md bg-accent-soft px-2 py-0.5 text-sm font-semibold text-accent">
          {display}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      <span className="text-[11px] text-muted">{hint}</span>
    </div>
  );
}
