"use client";

import { useCallback, useEffect, useState } from "react";
import { adminApi } from "@/lib/api";

export default function AdminSettingsPage() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const [form, setForm] = useState<{
    stripe_key: string;
    payu_key: string;
    starter_price_dollars: string | number;
    pro_price_dollars: string | number;
    business_price_dollars: string | number;
  }>({
    stripe_key: "",
    payu_key: "",
    starter_price_dollars: 29,
    pro_price_dollars: 79,
    business_price_dollars: 199,
  });

  const loadSettings = useCallback(async () => {
    setLoading(true);
    setMsg(null);
    try {
      const data = await adminApi.settings();
      setForm({
        stripe_key: data.stripe_key || "",
        payu_key: data.payu_key || "",
        starter_price_dollars: (data.starter_price_cents || 2900) / 100,
        pro_price_dollars: (data.pro_price_cents || 7900) / 100,
        business_price_dollars: (data.business_price_cents || 19900) / 100,
      });
    } catch (e) {
      setMsg({ type: "error", text: e instanceof Error ? e.message : "Failed to load settings" });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Initial fetch on mount.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadSettings();
  }, [loadSettings]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    try {
      await adminApi.updateSettings({
        stripe_key: form.stripe_key,
        payu_key: form.payu_key,
        starter_price_cents: Math.round((parseFloat(String(form.starter_price_dollars)) || 0) * 100),
        pro_price_cents: Math.round((parseFloat(String(form.pro_price_dollars)) || 0) * 100),
        business_price_cents: Math.round((parseFloat(String(form.business_price_dollars)) || 0) * 100),
      });
      setMsg({ type: "success", text: "Settings and pricing updated successfully!" });
    } catch (e) {
      setMsg({ type: "error", text: e instanceof Error ? e.message : "Failed to update settings" });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="text-sm text-muted">Loading configuration...</div>;
  }

  return (
    <div className="max-w-4xl space-y-8">
      <div>
        <h2 className="text-2xl font-semibold tracking-tight">System Settings & Pricing</h2>
        <p className="text-sm text-muted mt-1">
          Configure payment gateways (Stripe & PayU) and set platform subscription pricing.
        </p>
      </div>

      {msg && (
        <div
          className={`p-4 rounded-lg text-sm border ${
            msg.type === "success"
              ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
              : "bg-red-500/10 border-red-500/20 text-red-400"
          }`}
        >
          {msg.text}
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-8">
        {/* Payment Gateways Section */}
        <div className="card p-6 border-white/5 shadow-xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10 space-y-5">
            <div className="border-b border-white/5 pb-3">
              <h3 className="text-lg font-semibold flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-blue-400 inline-block"></span>
                Payment Gateway Keys
              </h3>
              <p className="text-xs text-muted mt-1">
                Manage backend API secret keys for Stripe and PayU integrations.
              </p>
            </div>

            <div className="space-y-4">
              <div>
                <label className="text-xs font-medium text-foreground block mb-1">
                  Stripe Secret Key (sk_test_... / sk_live_...)
                </label>
                <div className="relative">
                  <input
                    type="password"
                    value={form.stripe_key}
                    onChange={(e) => setForm({ ...form, stripe_key: e.target.value })}
                    placeholder="sk_test_..."
                    className="input w-full font-mono text-sm"
                  />
                </div>
                <p className="text-xs text-muted mt-1">
                  Used for credit cards, automated subscription billing, and webhooks.
                </p>
              </div>

              <div>
                <label className="text-xs font-medium text-foreground block mb-1">
                  PayU API Key / Merchant Secret
                </label>
                <div className="relative">
                  <input
                    type="password"
                    value={form.payu_key}
                    onChange={(e) => setForm({ ...form, payu_key: e.target.value })}
                    placeholder="payu_secret_key_..."
                    className="input w-full font-mono text-sm"
                  />
                </div>
                <p className="text-xs text-muted mt-1">
                  Used for alternate regional payment processing and PayU checkout.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Subscription Pricing Section */}
        <div className="card p-6 border-white/5 shadow-xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10 space-y-5">
            <div className="border-b border-white/5 pb-3">
              <h3 className="text-lg font-semibold flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-emerald-400 inline-block"></span>
                Subscription Plan Pricing
              </h3>
              <p className="text-xs text-muted mt-1">
                Change public catalog prices per month for each subscription tier.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
              {/* Starter */}
              <div className="p-4 rounded-xl bg-white/[0.02] border border-white/5 space-y-2">
                <span className="text-xs font-semibold text-muted uppercase tracking-wider">
                  Starter Plan
                </span>
                <div className="flex items-center gap-2">
                  <span className="text-lg font-bold text-muted">$</span>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={form.starter_price_dollars}
                    onChange={(e) =>
                      setForm({ ...form, starter_price_dollars: e.target.value })
                    }
                    className="input w-full text-lg font-bold"
                  />
                  <span className="text-xs text-muted">/mo</span>
                </div>
                <p className="text-xs text-muted">1 Business, 30-day forecast, basic simulator</p>
              </div>

              {/* Pro */}
              <div className="p-4 rounded-xl bg-white/[0.02] border border-white/5 space-y-2">
                <span className="text-xs font-semibold text-muted uppercase tracking-wider">
                  Pro Plan
                </span>
                <div className="flex items-center gap-2">
                  <span className="text-lg font-bold text-muted">$</span>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={form.pro_price_dollars}
                    onChange={(e) =>
                      setForm({ ...form, pro_price_dollars: e.target.value })
                    }
                    className="input w-full text-lg font-bold"
                  />
                  <span className="text-xs text-muted">/mo</span>
                </div>
                <p className="text-xs text-muted">5 Businesses, 90-day forecast, full AI optimizer</p>
              </div>

              {/* Business */}
              <div className="p-4 rounded-xl bg-white/[0.02] border border-white/5 space-y-2">
                <span className="text-xs font-semibold text-muted uppercase tracking-wider">
                  Business Plan
                </span>
                <div className="flex items-center gap-2">
                  <span className="text-lg font-bold text-muted">$</span>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={form.business_price_dollars}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        business_price_dollars: e.target.value,
                      })
                    }
                    className="input w-full text-lg font-bold"
                  />
                  <span className="text-xs text-muted">/mo</span>
                </div>
                <p className="text-xs text-muted">Unlimited, 365-day forecast, priority AI</p>
              </div>
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-3 pt-2">
          <button
            type="button"
            onClick={loadSettings}
            disabled={saving}
            className="btn btn-outline text-sm"
          >
            Reset
          </button>
          <button
            type="submit"
            disabled={saving}
            className="btn btn-primary text-sm min-w-[120px]"
          >
            {saving ? "Saving Changes..." : "Save Settings"}
          </button>
        </div>
      </form>
    </div>
  );
}
