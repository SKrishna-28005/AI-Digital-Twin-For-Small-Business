"use client";

import { useMemo, useState, type FormEvent } from "react";

import { api } from "@/lib/api";
import type { BankInstructions, Plan, SubscribeParams } from "@/lib/types";

const BANKS = [
  "State Bank of India",
  "HDFC Bank",
  "ICICI Bank",
  "Axis Bank",
  "Punjab National Bank",
  "Kotak Mahindra Bank",
  "Bank of Baroda",
  "Canara Bank",
];

const METHODS = [
  { id: "card", title: "Credit / Debit card", sub: "Visa, Mastercard, Amex", tag: "Stripe" },
  { id: "upi", title: "UPI", sub: "GPay, PhonePe, Paytm", tag: "PayU" },
  { id: "netbanking", title: "Netbanking", sub: "All major banks", tag: "PayU" },
  { id: "bank_transfer", title: "Bank transfer", sub: "NEFT / IMPS", tag: "Manual" },
] as const;

type Method = (typeof METHODS)[number]["id"];

function formatCardNumber(value: string): string {
  const digits = value.replace(/\D/g, "").slice(0, 19);
  return digits.replace(/(.{4})/g, "$1 ").trim();
}

function brandOf(number: string): string {
  const n = number.replace(/\D/g, "");
  if (n.startsWith("4")) return "Visa";
  if (n.startsWith("34") || n.startsWith("37")) return "Amex";
  if (["51", "52", "53", "54", "55"].some((p) => n.startsWith(p))) return "Mastercard";
  if (n.startsWith("6")) return "Discover";
  return "Card";
}

export default function CheckoutModal({
  plan,
  onClose,
  onSuccess,
}: {
  plan: Plan;
  onClose: () => void;
  onSuccess: () => void;
}) {
  const [method, setMethod] = useState<Method>("card");

  const [number, setNumber] = useState("");
  const [holder, setHolder] = useState("");
  const [expMonth, setExpMonth] = useState("");
  const [expYear, setExpYear] = useState("");
  const [cvc, setCvc] = useState("");
  const [vpa, setVpa] = useState("");
  const [bank, setBank] = useState("");

  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [bankInfo, setBankInfo] = useState<BankInstructions | null>(null);
  const [error, setError] = useState<string | null>(null);

  const brand = useMemo(() => brandOf(number), [number]);
  const price = `$${(plan.price_cents / 100).toFixed(2)}`;
  const isBankTransfer = method === "bank_transfer";

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    let payload: SubscribeParams;
    if (method === "card") {
      const digits = number.replace(/\D/g, "");
      if (digits.length < 13) return setError("Enter a valid card number.");
      const m = Number(expMonth);
      const y = Number(expYear.length === 2 ? `20${expYear}` : expYear);
      if (!m || m < 1 || m > 12) return setError("Enter a valid expiry month.");
      if (!y || y < new Date().getFullYear()) return setError("Enter a valid expiry year.");
      if (cvc.replace(/\D/g, "").length < 3) return setError("Enter a valid CVC.");
      payload = {
        method: "card",
        card: { number: digits, exp_month: m, exp_year: y, cvc, holder: holder || "Card holder" },
      };
    } else if (method === "upi") {
      const v = vpa.trim().toLowerCase();
      if (!v || !v.includes("@")) return setError("UPI ID must look like name@bankhandle.");
      payload = { method: "upi", upi: { vpa: v } };
    } else if (method === "netbanking") {
      if (!bank) return setError("Select a bank for netbanking.");
      payload = { method: "netbanking", netbanking: { bank } };
    } else {
      payload = { method: "bank_transfer" };
    }

    setBusy(true);
    try {
      await api.subscribe(plan.id, payload);
      if (isBankTransfer) {
        try {
          setBankInfo(await api.bankInstructions());
        } catch {
          setBankInfo(null);
        }
      }
      setDone(true);
      setTimeout(onSuccess, isBankTransfer ? 2800 : 900);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Payment failed");
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 px-4 py-8">
      <div className="card max-h-[92vh] w-full max-w-md overflow-y-auto p-6">
        <div className="mb-4 flex items-start justify-between">
          <div>
            <h2 className="text-lg font-semibold tracking-tight">Subscribe to {plan.name}</h2>
            <p className="text-xs text-muted">{plan.tagline}</p>
          </div>
          <button onClick={onClose} className="text-muted transition hover:text-foreground" aria-label="Close">
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              <path d="M18 6 6 18M6 6l12 12" />
            </svg>
          </button>
        </div>

        {done ? (
          <div className="flex flex-col items-center gap-3 py-10 text-center">
            <div
              className="flex h-12 w-12 items-center justify-center rounded-full"
              style={{ background: "var(--good-soft)", color: "var(--good)" }}
            >
              <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M20 6 9 17l-5-5" />
              </svg>
            </div>
            <p className="font-semibold">
              {isBankTransfer ? "Transfer details on record" : "Payment successful"}
            </p>
            <p className="text-xs text-muted">
              {isBankTransfer
                ? "Your subscription is pending manual verification. We activate it within 24h of the transfer."
                : `Your ${plan.name} plan is active. Redirecting…`}
            </p>

            {isBankTransfer && bankInfo && (
              <div className="mt-2 w-full rounded-lg border border-border bg-surface-2/60 p-4 text-left">
                <p className="text-[10px] uppercase tracking-wide text-muted">Where to transfer</p>
                <dl className="mt-2 space-y-1 text-xs">
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted">Bank</dt>
                    <dd className="tnum text-right">{bankInfo.bank}</dd>
                  </div>
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted">Account</dt>
                    <dd className="tnum text-right">{bankInfo.account_name}</dd>
                  </div>
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted">A/c no.</dt>
                    <dd className="tnum text-right">{bankInfo.account_number}</dd>
                  </div>
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted">IFSC</dt>
                    <dd className="tnum text-right">{bankInfo.ifsc}</dd>
                  </div>
                  <div className="flex justify-between gap-3 border-t border-border pt-1">
                    <dt className="text-muted">Reference</dt>
                    <dd className="tnum text-right">{bankInfo.invoice}</dd>
                  </div>
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted">Amount</dt>
                    <dd className="tnum text-right">{price}</dd>
                  </div>
                </dl>
              </div>
            )}
          </div>
        ) : (
          <form onSubmit={submit} className="flex flex-col gap-4">
            <div className="flex items-center justify-between rounded-lg border border-border bg-surface-2/60 px-3 py-2 text-sm">
              <span className="text-muted">Total due today</span>
              <span className="tnum font-semibold">
                {price}
                <span className="text-muted"> /mo</span>
              </span>
            </div>

            <fieldset className="flex flex-col gap-2">
              <legend className="sr-only">Payment method</legend>
              {METHODS.map((m) => {
                const selected = method === m.id;
                return (
                  <label
                    key={m.id}
                    className={`flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-2.5 transition ${
                      selected
                        ? "border-accent/60 bg-surface-2"
                        : "border-border bg-transparent hover:border-border-strong"
                    }`}
                  >
                    <input
                      type="radio"
                      name="paymethod"
                      className="peer sr-only"
                      checked={selected}
                      onChange={() => setMethod(m.id)}
                    />
                    <span
                      className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full border ${
                        selected ? "border-accent" : "border-border-strong"
                      }`}
                    >
                      {selected && <span className="h-2 w-2 rounded-full bg-accent" />}
                    </span>
                    <span className="min-w-0">
                      <span className="block text-sm font-medium">{m.title}</span>
                      <span className="block truncate text-xs text-muted">{m.sub}</span>
                    </span>
                    <span className="ml-auto shrink-0 rounded border border-border px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-muted">
                      {m.tag}
                    </span>
                  </label>
                );
              })}
            </fieldset>

            <div className="flex flex-col gap-3">
              {method === "card" && (
                <>
                  <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
                    Card number
                    <div className="relative">
                      <input
                        className="input pr-16 tnum"
                        inputMode="numeric"
                        placeholder="4242 4242 4242 4242"
                        value={number}
                        onChange={(e) => setNumber(formatCardNumber(e.target.value))}
                        required
                      />
                      <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-muted">
                        {brand}
                      </span>
                    </div>
                  </label>

                  <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
                    Name on card
                    <input
                      className="input"
                      placeholder="Jordan Lee"
                      value={holder}
                      onChange={(e) => setHolder(e.target.value)}
                    />
                  </label>

                  <div className="grid grid-cols-3 gap-3">
                    <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
                      Month
                      <input
                        className="input tnum"
                        inputMode="numeric"
                        placeholder="12"
                        maxLength={2}
                        value={expMonth}
                        onChange={(e) => setExpMonth(e.target.value.replace(/\D/g, ""))}
                        required
                      />
                    </label>
                    <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
                      Year
                      <input
                        className="input tnum"
                        inputMode="numeric"
                        placeholder="2030"
                        maxLength={4}
                        value={expYear}
                        onChange={(e) => setExpYear(e.target.value.replace(/\D/g, ""))}
                        required
                      />
                    </label>
                    <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
                      CVC
                      <input
                        className="input tnum"
                        inputMode="numeric"
                        placeholder="123"
                        maxLength={4}
                        value={cvc}
                        onChange={(e) => setCvc(e.target.value.replace(/\D/g, ""))}
                        required
                      />
                    </label>
                  </div>
                </>
              )}

              {method === "upi" && (
                <label className="flex flex-col gap-1.5 text-xs font-medium text-muted">
                  UPI ID
                  <input
                    className="input tnum"
                    placeholder="yourname@okhdfc"
                    value={vpa}
                    onChange={(e) => setVpa(e.target.value)}
                    required
                  />
                </label>
              )}

              {method === "netbanking" && (
                <div className="flex flex-col gap-1.5">
                  <span className="text-xs font-medium text-muted">Select your bank</span>
                  <div className="max-h-44 overflow-y-auto rounded-lg border border-border bg-surface-2/40 p-1">
                    {BANKS.map((b) => {
                      const sel = bank === b;
                      return (
                        <label
                          key={b}
                          className={`flex cursor-pointer items-center gap-2.5 rounded-md px-2.5 py-2 transition ${
                            sel ? "bg-surface-2" : "hover:bg-surface-2/60"
                          }`}
                        >
                          <input
                            type="radio"
                            name="bank"
                            className="peer sr-only"
                            checked={sel}
                            onChange={() => setBank(b)}
                          />
                          <span
                            className={`flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-full border ${
                              sel ? "border-accent" : "border-border-strong"
                            }`}
                          >
                            {sel && <span className="h-1.5 w-1.5 rounded-full bg-accent" />}
                          </span>
                          <span className="text-sm">{b}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              )}

              {method === "bank_transfer" && (
                <div className="flex flex-col gap-2 rounded-lg border border-border bg-surface-2/60 p-4 text-xs text-muted">
                  <p>
                    Transfer <span className="tnum text-foreground">{price}</span> via NEFT / IMPS / UPI, then confirm
                    below. We verify manually and activate your plan within 24 hours.
                  </p>
                  <ul className="list-disc space-y-1 pl-4">
                    <li>Account details and your invoice reference appear after you confirm.</li>
                    <li>Your plan stays on hold until the payment is verified.</li>
                  </ul>
                </div>
              )}
            </div>

            {error && (
              <p className="text-xs" style={{ color: "var(--bad)" }}>
                {error}
              </p>
            )}

            <button type="submit" className="btn btn-primary w-full py-2.5" disabled={busy}>
              {busy
                ? "Processing…"
                : isBankTransfer
                  ? `Confirm bank transfer of ${price}`
                  : `Pay ${price} and activate`}
            </button>

            <p className="text-center text-[11px] text-muted">
              {method === "card" &&
                "Test mode — no real charge. Try card 4242 4242 4242 4242, any future expiry, any CVC."}
              {method === "upi" && "Powered by PayU (simulated). Any UPI ID works."}
              {method === "netbanking" && "Powered by PayU (simulated). Select any bank."}
              {method === "bank_transfer" && "Manual verification. Nothing is charged."}
            </p>
          </form>
        )}
      </div>
    </div>
  );
}