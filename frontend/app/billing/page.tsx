"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { BankInstructions, Invoice, PaymentMethod } from "@/lib/types";
import AppNav from "@/components/AppNav";
import AddCardModal from "@/components/AddCardModal";

const fmtDate = (iso: string | null) =>
  iso ? new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }) : "—";

const fmtMoney = (cents: number) => `$${(cents / 100).toFixed(2)}`;

export default function BillingPage() {
  const router = useRouter();
  const { user, subscription, loading, refresh } = useAuth();
  const [methods, setMethods] = useState<PaymentMethod[]>([]);
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [bankInfo, setBankInfo] = useState<BankInstructions | null>(null);
  const [addOpen, setAddOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [pm, inv] = await Promise.all([api.paymentMethods(), api.invoices()]);
      setMethods(pm);
      setInvoices(inv);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load billing");
    }
  }, []);

  useEffect(() => {
    if (!loading && !user) router.replace("/login?next=/billing");
  }, [loading, user, router]);

  useEffect(() => {
    // Load billing data once the session is available.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (user) void load();
  }, [user, load]);

  useEffect(() => {
    // Fetch bank-transfer details when a transfer is awaiting verification.
    if (user && subscription?.status === "pending") {
      api.bankInstructions().then(setBankInfo).catch(() => setBankInfo(null));
    } else if (bankInfo) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setBankInfo(null);
    }
  }, [user, subscription?.status, bankInfo]);

  const handleCancel = async () => {
    try {
      await api.cancelSubscription();
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not cancel");
    }
  };

  const handleVerify = async (id: number) => {
    try {
      await api.verifyTransfer(id);
      setError(null);
      await refresh();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not verify payment");
    }
  };

  const handleDefault = async (id: number) => {
    try {
      await api.setDefaultPaymentMethod(id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update card");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await api.deletePaymentMethod(id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not remove card");
    }
  };

  if (loading || !user) {
    return (
      <div className="min-h-screen">
        <AppNav active="billing" />
        <div className="mx-auto max-w-6xl px-4 py-16 text-sm text-muted">Loading…</div>
      </div>
    );
  }

  const planLabel = subscription?.plan
    ? subscription.plan.charAt(0).toUpperCase() + subscription.plan.slice(1)
    : "No plan";

  const pendingInvoice = invoices.find((i) => i.status === "pending");

  const pmTitle = (pm: PaymentMethod): string =>
    pm.kind === "upi"
      ? `UPI · ${pm.details || pm.holder}`
      : pm.kind === "netbanking"
        ? `Netbanking · ${pm.details || pm.brand}`
        : `Card ···· ${pm.last4}`;

  const pmChip = (pm: PaymentMethod): string =>
    pm.kind === "card" ? pm.brand.toUpperCase() : pm.kind === "upi" ? "UPI" : "NETB";

  const pmSub = (pm: PaymentMethod): string => {
    if (pm.kind === "card")
      return `${pm.holder || "Card holder"} · exp ${String(pm.exp_month).padStart(2, "0")}/${pm.exp_year}`;
    return pm.details || pm.brand;
  };

  const statusStyle = (status: string) =>
    status === "paid"
      ? { background: "var(--good-soft)", color: "var(--good)", borderColor: "transparent" }
      : status === "pending"
        ? { background: "rgba(234,179,8,0.15)", color: "#eab308", borderColor: "transparent" }
        : {};

  return (
    <div className="min-h-screen">
      <AppNav active="billing" />

      <main className="mx-auto max-w-5xl px-4 pb-16 pt-10">
        <h2 className="text-2xl font-semibold tracking-tight">Billing &amp; account</h2>
        <p className="mt-1 text-sm text-muted">Manage your plan, payment methods and invoices.</p>

        {error && (
          <div className="mt-4 rounded-lg border px-4 py-2.5 text-sm" style={{ background: "var(--bad-soft)", color: "var(--bad)", borderColor: "rgba(248,113,113,0.25)" }}>
            {error}
          </div>
        )}

        <section className="card mt-6 p-8 shadow-xl border-white/5 relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10 flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-xs uppercase tracking-wide text-muted">Current plan</p>
              <div className="mt-1 flex items-center gap-2">
                <span className="text-2xl font-semibold tracking-tight">{planLabel}</span>
                <span className="chip">{subscription?.status ?? "inactive"}</span>
              </div>
              <p className="mt-1 text-sm text-muted">
                {subscription?.status === "trialing"
                  ? `Trial ends ${fmtDate(subscription.trial_end)}`
                  : subscription?.status === "pending"
                    ? "Awaiting bank-transfer verification"
                    : subscription?.current_period_end
                      ? `Renews ${fmtDate(subscription.current_period_end)}`
                      : "No active period"}
                {subscription ? ` · ${fmtMoney(subscription.price_cents)}/mo` : ""}
              </p>
            </div>
            <div className="flex gap-2">
              <Link href="/pricing" className="btn btn-primary">
                Change plan
              </Link>
              {subscription && (subscription.status === "trialing" || subscription.status === "active") && (
                <button onClick={handleCancel} className="btn btn-outline">
                  Cancel
                </button>
              )}
            </div>
          </div>

          {subscription?.status === "pending" && (
            <div
              className="mt-5 rounded-lg border px-4 py-3"
              style={{ borderColor: "rgba(234,179,8,0.3)", background: "rgba(234,179,8,0.08)" }}
            >
              <p className="text-sm font-medium" style={{ color: "#eab308" }}>
                Awaiting bank-transfer verification
              </p>
              <p className="mt-1 text-xs text-muted">
                {bankInfo
                  ? `Transfer ${fmtMoney(bankInfo.amount_cents ?? subscription.price_cents)} to ${bankInfo.account_name} — ${bankInfo.bank}, A/c ${bankInfo.account_number}, IFSC ${bankInfo.ifsc}, reference ${bankInfo.invoice ?? "your email"}.`
                  : "Loading transfer details…"}
              </p>
              {pendingInvoice && (
                <div className="mt-3 flex flex-wrap gap-2">
                  <button onClick={() => handleVerify(pendingInvoice.id)} className="btn btn-primary">
                    I&apos;ve sent the payment — verify
                  </button>
                </div>
              )}
            </div>
          )}
        </section>

        <section className="card mt-6 p-8 shadow-xl border-white/5 relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Payment methods</h3>
            <button onClick={() => setAddOpen(true)} className="btn btn-ghost">
              Add card
            </button>
          </div>

          <div className="mt-4 flex flex-col gap-2">
            {methods.length === 0 && <p className="text-sm text-muted">No payment methods on file yet.</p>}
            {methods.map((pm) => (
              <div key={pm.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-surface-2/50 px-4 py-3">
                <div className="flex items-center gap-3">
                  <span className="flex h-8 w-11 items-center justify-center rounded-md border border-border bg-background text-[10px] font-semibold uppercase text-muted">
                    {pmChip(pm)}
                  </span>
                  <div className="leading-tight">
                    <p className="tnum text-sm font-medium">{pmTitle(pm)}</p>
                    <p className="text-xs text-muted">{pmSub(pm)}</p>
                  </div>
                  {pm.is_default && <span className="chip">Default</span>}
                </div>
                <div className="flex gap-2 text-xs">
                  {!pm.is_default && (
                    <button onClick={() => handleDefault(pm.id)} className="text-muted transition hover:text-foreground">
                      Make default
                    </button>
                  )}
                  <button onClick={() => handleDelete(pm.id)} className="transition hover:opacity-80" style={{ color: "var(--bad)" }}>
                    Remove
                  </button>
                </div>
              </div>
            ))}
          </div>
          </div>
        </section>

        <section className="card mt-6 p-8 shadow-xl border-white/5 relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10">
          <h3 className="text-sm font-semibold">Invoices</h3>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-xs uppercase tracking-wide text-muted">
                  <th className="pb-2 font-medium">Invoice</th>
                  <th className="pb-2 font-medium">Date</th>
                  <th className="pb-2 font-medium">Plan</th>
                  <th className="pb-2 font-medium">Method</th>
                  <th className="pb-2 font-medium">Amount</th>
                  <th className="pb-2 font-medium">Status</th>
                </tr>
              </thead>
              <tbody>
                {invoices.length === 0 && (
                  <tr>
                    <td colSpan={6} className="py-3 text-muted">
                      No invoices yet.
                    </td>
                  </tr>
                )}
                {invoices.map((inv) => (
                  <tr key={inv.id} className="border-t border-border">
                    <td className="tnum py-3">{inv.number}</td>
                    <td className="py-3 text-muted">{fmtDate(inv.created_at)}</td>
                    <td className="py-3 capitalize">{inv.plan}</td>
                    <td className="py-3 text-muted">{inv.payment_method || "Card"}</td>
                    <td className="tnum py-3">{fmtMoney(inv.amount_cents)}</td>
                    <td className="py-3">
                      <span className="chip" style={statusStyle(inv.status)}>
                        {inv.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </div>
        </section>
      </main>

      {addOpen && (
        <AddCardModal
          onClose={() => setAddOpen(false)}
          onSuccess={async () => {
            setAddOpen(false);
            await load();
          }}
        />
      )}
    </div>
  );
}
