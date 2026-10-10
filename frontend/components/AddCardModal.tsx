"use client";

import { useState, type FormEvent } from "react";

import { api } from "@/lib/api";

export default function AddCardModal({
  onClose,
  onSuccess,
}: {
  onClose: () => void;
  onSuccess: () => void;
}) {
  const [number, setNumber] = useState("");
  const [holder, setHolder] = useState("");
  const [expMonth, setExpMonth] = useState("");
  const [expYear, setExpYear] = useState("");
  const [cvc, setCvc] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    const digits = number.replace(/\D/g, "");
    if (digits.length < 13) return setError("Enter a valid card number.");
    const m = Number(expMonth);
    const y = Number(expYear.length === 2 ? `20${expYear}` : expYear);
    if (!m || m < 1 || m > 12) return setError("Enter a valid expiry month.");
    if (!y || y < new Date().getFullYear()) return setError("Enter a valid expiry year.");
    if (cvc.replace(/\D/g, "").length < 3) return setError("Enter a valid CVC.");

    setBusy(true);
    try {
      await api.addPaymentMethod({
        number: digits,
        exp_month: m,
        exp_year: y,
        cvc,
        holder: holder || "Card holder",
      });
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add card");
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 px-4 py-8">
      <div className="card w-full max-w-md p-6">
        <div className="mb-4 flex items-start justify-between">
          <h2 className="text-lg font-semibold tracking-tight">Add payment method</h2>
          <button onClick={onClose} className="text-muted transition hover:text-foreground" aria-label="Close">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              <path d="M18 6 6 18M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={submit} className="flex flex-col gap-4">
          <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
            Card number
            <input
              className="input tnum"
              inputMode="numeric"
              placeholder="4242 4242 4242 4242"
              value={number.replace(/(.{4})/g, "$1 ").trim()}
              onChange={(e) => setNumber(e.target.value.replace(/\D/g, "").slice(0, 19))}
              required
            />
          </label>
          <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
            Name on card
            <input className="input" placeholder="Jordan Lee" value={holder} onChange={(e) => setHolder(e.target.value)} />
          </label>
          <div className="grid grid-cols-3 gap-3">
            <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
              Month
              <input className="input tnum" inputMode="numeric" placeholder="12" maxLength={2} value={expMonth} onChange={(e) => setExpMonth(e.target.value.replace(/\D/g, ""))} required />
            </label>
            <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
              Year
              <input className="input tnum" inputMode="numeric" placeholder="2030" maxLength={4} value={expYear} onChange={(e) => setExpYear(e.target.value.replace(/\D/g, ""))} required />
            </label>
            <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
              CVC
              <input className="input tnum" inputMode="numeric" placeholder="123" maxLength={4} value={cvc} onChange={(e) => setCvc(e.target.value.replace(/\D/g, ""))} required />
            </label>
          </div>

          {error && (
            <p className="text-xs" style={{ color: "var(--bad)" }}>
              {error}
            </p>
          )}

          <button type="submit" className="btn btn-primary w-full py-2.5" disabled={busy}>
            {busy ? "Saving…" : "Save card"}
          </button>
          <p className="text-center text-[11px] text-muted">Test mode — stored as brand + last4 only.</p>
        </form>
      </div>
    </div>
  );
}
