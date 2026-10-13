"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { adminApi } from "@/lib/api";
import type { AdminDashboardData } from "@/lib/types";

const fmtMoney = (cents: number) => `$${(cents / 100).toFixed(2)}`;
const fmtDate = (iso: string) => new Date(iso).toLocaleDateString();

export default function AdminDashboard() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [data, setData] = useState<AdminDashboardData | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  useEffect(() => {
    if (user) {
      adminApi.dashboard()
        .then(setData)
        .catch((e) => setErr(e.message));
    }
  }, [user]);

  const verify = async (id: number) => {
    try {
      await adminApi.verifyInvoice(id);
      const newData = await adminApi.dashboard();
      setData(newData);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Verification failed");
    }
  };

  if (loading || !data) {
    return (
      <div className="text-sm text-muted">Loading Admin Dashboard...</div>
    );
  }

  return (
    <div>
      <h2 className="text-2xl font-semibold tracking-tight">Dashboard Overview</h2>
        {err && <div className="mt-4 rounded border px-4 py-2 text-sm text-red-500 bg-red-500/10 border-red-500/20">{err}</div>}

        <div className="mt-8 grid grid-cols-1 gap-6 md:grid-cols-3">
          <div className="card p-6 border-white/5 shadow-xl relative overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
            <div className="relative z-10">
              <p className="text-xs uppercase tracking-wide text-muted">Total Users</p>
              <p className="mt-2 text-3xl font-semibold">{data.kpis.total_users}</p>
            </div>
          </div>
          <div className="card p-6 border-white/5 shadow-xl relative overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
            <div className="relative z-10">
              <p className="text-xs uppercase tracking-wide text-muted">Active Subscriptions</p>
              <p className="mt-2 text-3xl font-semibold">{data.kpis.active_subscriptions}</p>
            </div>
          </div>
          <div className="card p-6 border-white/5 shadow-xl relative overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
            <div className="relative z-10">
              <p className="text-xs uppercase tracking-wide text-muted">MRR (Demo)</p>
              <p className="mt-2 text-3xl font-semibold text-good">{fmtMoney(data.kpis.mrr_cents)}</p>
            </div>
          </div>
        </div>

        <section className="mt-10 card p-6 border-white/5 shadow-xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10">
            <h3 className="text-lg font-semibold mb-4">Pending Bank Transfers</h3>
            {data.pending_invoices.length === 0 ? (
              <p className="text-sm text-muted">No pending transfers.</p>
            ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="text-muted border-b border-white/5 pb-2">
                    <th className="pb-2 font-medium">Invoice</th>
                    <th className="pb-2 font-medium">User ID</th>
                    <th className="pb-2 font-medium">Amount</th>
                    <th className="pb-2 font-medium">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {data.pending_invoices.map((inv) => (
                    <tr key={inv.id} className="border-b border-white/5 last:border-0">
                      <td className="py-3">{inv.number}</td>
                      <td className="py-3">{inv.user_id}</td>
                      <td className="py-3">{fmtMoney(inv.amount_cents)}</td>
                      <td className="py-3">
                        <button onClick={() => verify(inv.id)} className="btn btn-primary text-xs px-2 py-1">
                          Mark Paid
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </section>

        <section className="mt-10 card p-6 border-white/5 shadow-xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10">
            <h3 className="text-lg font-semibold mb-4">Recent Users</h3>
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-muted border-b border-white/5 pb-2">
                  <th className="pb-2 font-medium">ID</th>
                  <th className="pb-2 font-medium">Name</th>
                  <th className="pb-2 font-medium">Email</th>
                  <th className="pb-2 font-medium">Joined</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_users.map((u) => (
                  <tr key={u.id} className="border-b border-white/5 last:border-0">
                    <td className="py-3">{u.id}</td>
                    <td className="py-3">{u.name || "—"}</td>
                    <td className="py-3">{u.email}</td>
                    <td className="py-3">{fmtDate(u.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
    </div>
  );
}
