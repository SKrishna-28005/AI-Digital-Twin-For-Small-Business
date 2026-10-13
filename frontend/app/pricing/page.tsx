"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Plan } from "@/lib/types";
import AppNav from "@/components/AppNav";
import CheckoutModal from "@/components/CheckoutModal";

export default function PricingPage() {
  const router = useRouter();
  const { user, subscription, loading, refresh } = useAuth();
  const [plans, setPlans] = useState<Plan[]>([]);
  const [selected, setSelected] = useState<Plan | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace("/login?next=/pricing");
  }, [loading, user, router]);

  useEffect(() => {
    api.plans().then(setPlans).catch(() => setPlans([]));
  }, []);

  if (loading || !user) {
    return (
      <div className="min-h-screen">
        <AppNav active="pricing" />
        <div className="mx-auto max-w-6xl px-4 py-16 text-sm text-muted">Loading…</div>
      </div>
    );
  }

  const currentPlan = subscription?.plan;
  const isActive = subscription?.status === "trialing" || subscription?.status === "active";

  return (
    <div className="min-h-screen">
      <AppNav active="pricing" />

      <main className="mx-auto max-w-6xl px-4 pb-16 pt-10">
        <section className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-semibold tracking-tight">Plans that scale with your business</h2>
          <p className="mt-3 text-sm text-muted">
            Start with a free {subscription?.plan ? "" : "7-day "}trial. Upgrade any time — cancel whenever.
          </p>
          {subscription && (
            <p className="mt-3 inline-flex chip">
              Current: {currentPlan} · {subscription.status}
            </p>
          )}
        </section>

        <div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-3">
          {plans.map((plan) => {
            const isCurrent = isActive && currentPlan === plan.id;
            const popular = plan.id === "pro";
            return (
              <div
                key={plan.id}
                className={`card relative flex flex-col p-8 transition-all duration-300 hover:-translate-y-1 ${
                  popular 
                    ? "border-accent ring-1 ring-accent shadow-[0_0_40px_-15px_rgba(110,155,255,0.4)] scale-105 z-10" 
                    : "border-white/5 shadow-xl hover:shadow-2xl"
                }`}
              >
                {popular && (
                  <span className="chip absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-1 font-bold shadow-lg" style={{ background: "var(--accent-soft)", color: "var(--accent)", borderColor: "var(--accent)" }}>
                    Most popular
                  </span>
                )}
                <h3 className="text-lg font-semibold">{plan.name}</h3>
                <p className="mt-1 text-xs text-muted">{plan.tagline}</p>

                <div className="mt-4 flex items-baseline gap-1">
                  <span className="tnum text-3xl font-semibold tracking-tight">
                    ${(plan.price_cents / 100).toFixed(plan.price_cents % 100 === 0 ? 0 : 2)}
                  </span>
                  <span className="text-sm text-muted">/month</span>
                </div>

                <ul className="mt-5 flex flex-1 flex-col gap-2.5 text-sm">
                  {plan.features.map((f) => (
                    <li key={f} className="flex items-start gap-2 text-muted">
                      <svg viewBox="0 0 24 24" className="mt-0.5 h-4 w-4 shrink-0" style={{ color: "var(--good)" }} fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M20 6 9 17l-5-5" />
                      </svg>
                      <span className="text-foreground">{f}</span>
                    </li>
                  ))}
                </ul>

                <button
                  onClick={() => setSelected(plan)}
                  disabled={isCurrent}
                  className={`btn mt-6 w-full py-2.5 ${isCurrent ? "btn-ghost" : "btn-primary"}`}
                >
                  {isCurrent ? "Current plan" : `Choose ${plan.name}`}
                </button>
              </div>
            );
          })}
        </div>

        {plans.length === 0 && (
          <p className="mt-10 text-center text-sm text-muted">Loading plans…</p>
        )}
      </main>

      {selected && (
        <CheckoutModal
          plan={selected}
          onClose={() => setSelected(null)}
          onSuccess={async () => {
            setSelected(null);
            await refresh();
            router.push("/");
          }}
        />
      )}
    </div>
  );
}
