"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { adminApi } from "@/lib/api";
import type { AdminPaymentMethod, AdminSubscription } from "@/lib/types";

const fmtMoney = (cents: number) => `$${(cents / 100).toFixed(2)}`;
const fmtDate = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString() : "—");

export default function AdminBillingPage() {
  const [subs, setSubs] = useState<AdminSubscription[]>([]);
  const [methods, setMethods] = useState<AdminPaymentMethod[]>([]);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [editingSub, setEditingSub] = useState<number | null>(null);
  const [editForm, setEditForm] = useState({ plan: "", status: "", price_cents: 0 });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [s, m] = await Promise.all([adminApi.subscriptions(), adminApi.paymentMethods()]);
      setSubs(s);
      setMethods(m);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to load billing data");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Initial fetch on mount.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, [load]);

  const startEdit = (sub: AdminSubscription) => {
    setEditingSub(sub.id);
    setEditForm({ plan: sub.plan, status: sub.status, price_cents: sub.price_cents });
  };

  const saveEdit = async () => {
    if (editingSub === null) return;
    try {
      await adminApi.updateSubscription(editingSub, editForm);
      setEditingSub(null);
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to save changes");
    }
  };

  if (loading && subs.length === 0) {
    return <div className="text-sm text-muted">Loading billing data...</div>;
  }

  return (
    <div>
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Billing & Subscriptions</h2>
          <p className="text-sm text-muted mt-1">
            Manage user subscriptions, override individual rates, and review payment methods.
          </p>
        </div>
        <Link href="/admin/settings" className="btn btn-outline text-sm">
          ⚙️ Global Pricing & Gateway Keys
        </Link>
      </div>
      {err && <div className="mt-4 rounded border px-4 py-2 text-sm text-red-500 bg-red-500/10 border-red-500/20">{err}</div>}

      {/* Subscriptions */}
      <section className="mt-8">
        <h3 className="text-lg font-semibold mb-4">Subscriptions</h3>
        <div className="card p-0 border-white/5 shadow-xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-muted border-b border-white/5 bg-white/5">
                  <th className="p-4 font-medium">User</th>
                  <th className="p-4 font-medium">Plan</th>
                  <th className="p-4 font-medium">Status</th>
                  <th className="p-4 font-medium">Price</th>
                  <th className="p-4 font-medium">Period End</th>
                  <th className="p-4 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {subs.map((s) => (
                  <tr key={s.id} className="border-b border-white/5 last:border-0 hover:bg-white/[0.02] transition-colors">
                    <td className="p-4">
                      <div className="font-medium">{s.user_email}</div>
                      <div className="text-xs text-muted">{s.user_name}</div>
                    </td>
                    <td className="p-4">
                      {editingSub === s.id ? (
                        <select value={editForm.plan} onChange={(e) => setEditForm({ ...editForm, plan: e.target.value })} className="input py-1 text-xs w-24">
                          <option value="starter">Starter</option>
                          <option value="pro">Pro</option>
                          <option value="business">Business</option>
                        </select>
                      ) : (
                        <span className="inline-flex items-center rounded px-2 py-0.5 text-xs font-medium bg-white/10 text-foreground capitalize">{s.plan}</span>
                      )}
                    </td>
                    <td className="p-4">
                      {editingSub === s.id ? (
                        <select value={editForm.status} onChange={(e) => setEditForm({ ...editForm, status: e.target.value })} className="input py-1 text-xs w-24">
                          <option value="trialing">Trialing</option>
                          <option value="active">Active</option>
                          <option value="canceled">Canceled</option>
                          <option value="pending">Pending</option>
                        </select>
                      ) : (
                        <span className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ${s.status === "active" ? "bg-green-500/10 text-green-400" : s.status === "trialing" ? "bg-blue-500/10 text-blue-400" : "bg-red-500/10 text-red-400"}`}>
                          {s.status}
                        </span>
                      )}
                    </td>
                    <td className="p-4">
                      {editingSub === s.id ? (
                        <input type="number" value={editForm.price_cents} onChange={(e) => setEditForm({ ...editForm, price_cents: parseInt(e.target.value) || 0 })} className="input py-1 text-xs w-20" />
                      ) : (
                        fmtMoney(s.price_cents)
                      )}
                    </td>
                    <td className="p-4 text-muted">{fmtDate(s.current_period_end)}</td>
                    <td className="p-4 text-right">
                      {editingSub === s.id ? (
                        <div className="flex justify-end gap-2">
                          <button onClick={saveEdit} className="btn btn-primary text-xs px-2 py-1 h-auto min-h-0">Save</button>
                          <button onClick={() => setEditingSub(null)} className="btn btn-outline text-xs px-2 py-1 h-auto min-h-0">Cancel</button>
                        </div>
                      ) : (
                        <button onClick={() => startEdit(s)} className="btn btn-outline text-xs px-2 py-1 h-auto min-h-0">Edit</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Payment Methods */}
      <section className="mt-10">
        <h3 className="text-lg font-semibold mb-4">Payment Methods</h3>
        <div className="card p-0 border-white/5 shadow-xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-muted border-b border-white/5 bg-white/5">
                  <th className="p-4 font-medium">User</th>
                  <th className="p-4 font-medium">Type</th>
                  <th className="p-4 font-medium">Brand</th>
                  <th className="p-4 font-medium">Last 4</th>
                  <th className="p-4 font-medium">Holder</th>
                  <th className="p-4 font-medium">Details</th>
                  <th className="p-4 font-medium">Default</th>
                </tr>
              </thead>
              <tbody>
                {methods.length === 0 ? (
                  <tr><td colSpan={7} className="p-4 text-center text-muted">No payment methods on file.</td></tr>
                ) : (
                  methods.map((pm) => (
                    <tr key={pm.id} className="border-b border-white/5 last:border-0 hover:bg-white/[0.02] transition-colors">
                      <td className="p-4">{pm.user_email}</td>
                      <td className="p-4"><span className="capitalize">{pm.kind}</span></td>
                      <td className="p-4">{pm.brand}</td>
                      <td className="p-4">···· {pm.last4}</td>
                      <td className="p-4">{pm.holder || "—"}</td>
                      <td className="p-4 text-muted">{pm.details || "—"}</td>
                      <td className="p-4">
                        {pm.is_default ? (
                          <span className="inline-flex items-center rounded px-2 py-0.5 text-xs font-medium bg-green-500/10 text-green-400">Default</span>
                        ) : (
                          <span className="text-muted text-xs">—</span>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
