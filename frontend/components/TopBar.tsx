"use client";

import type { Business } from "@/lib/types";

interface TopBarProps {
  businesses: Business[];
  business: Business | null;
  onSelect: (businessId: string) => void;
  apiStatus: "ok" | "down" | "checking";
}

export default function TopBar({ businesses, business, onSelect, apiStatus }: TopBarProps) {
  return (
    <header className="mb-6 flex flex-wrap items-center justify-between gap-3 py-5">
      <div>
        <h1 className="text-xl font-bold tracking-tight">
          AI Digital Twin <span className="text-accent">for Small Businesses</span>
        </h1>
        <p className="text-sm text-muted">
          Test what-if decisions before committing real resources
        </p>
      </div>

      <div className="flex items-center gap-3">
        {apiStatus === "down" && (
          <span className="chip" style={{ background: "var(--bad-soft)", color: "var(--bad)", borderColor: "transparent" }}>
            Backend offline — start `uvicorn app.main:app`
          </span>
        )}
        {apiStatus === "ok" && (
          <span className="chip" style={{ background: "var(--good-soft)", color: "var(--good)", borderColor: "transparent" }}>
            API online
          </span>
        )}

        <select
          value={business?.business_id ?? ""}
          onChange={(e) => onSelect(e.target.value)}
          className="rounded-lg border border-border bg-surface px-3 py-2 text-sm font-medium outline-none focus:border-accent"
        >
          {businesses.length === 0 && <option value="">Loading businesses…</option>}
          {businesses.map((b) => (
            <option key={b.business_id} value={b.business_id}>
              {b.name}
            </option>
          ))}
        </select>
      </div>
    </header>
  );
}