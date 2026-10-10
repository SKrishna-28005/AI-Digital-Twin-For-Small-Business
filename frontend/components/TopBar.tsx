"use client";

import type { Business } from "@/lib/types";
import UserMenu from "@/components/UserMenu";

interface TopBarProps {
  businesses: Business[];
  business: Business | null;
  onSelect: (businessId: string) => void;
  apiStatus: "ok" | "down" | "checking";
}

export default function TopBar({ businesses, business, onSelect, apiStatus }: TopBarProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-white/5 bg-background/80 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3.5">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-surface-2">
            <svg viewBox="0 0 24 24" className="h-5 w-5 text-foreground" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="5" r="2.4" />
              <circle cx="5" cy="18" r="2.4" />
              <circle cx="19" cy="18" r="2.4" />
              <path d="M12 7.4 6.6 15.9M12 7.4l5.4 8.5M7.4 18h9.2" />
            </svg>
          </div>
          <div className="leading-tight">
            <h1 className="text-base font-semibold tracking-tight">
              AI Digital Twin <span className="text-muted">for Small Businesses</span>
            </h1>
            <p className="text-xs text-muted">Simulate decisions before you commit real money</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {apiStatus === "checking" && (
            <span className="chip">
              <span className="status-dot h-1.5 w-1.5 rounded-full bg-muted" />
              Connecting…
            </span>
          )}
          {apiStatus === "down" && (
            <span className="chip" style={{ background: "var(--bad-soft)", color: "var(--bad)", borderColor: "transparent" }}>
              <span className="h-1.5 w-1.5 rounded-full" style={{ background: "var(--bad)" }} />
              Backend offline
            </span>
          )}
          {apiStatus === "ok" && (
            <span className="chip" style={{ background: "var(--good-soft)", color: "var(--good)", borderColor: "transparent" }}>
              <span className="status-dot h-1.5 w-1.5 rounded-full" style={{ background: "var(--good)" }} />
              Live
            </span>
          )}

          <select
            value={business?.business_id ?? ""}
            onChange={(e) => onSelect(e.target.value)}
            className="input w-auto min-w-[12rem] py-2 font-medium"
            aria-label="Select business"
          >
            {businesses.length === 0 && <option value="">Loading businesses…</option>}
            {businesses.map((b) => (
              <option key={b.business_id} value={b.business_id}>
                {b.name}
              </option>
            ))}
          </select>

          <UserMenu />
        </div>
      </div>
    </header>
  );
}
