"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { useAuth } from "@/lib/auth";

export default function UserMenu() {
  const { user, subscription, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const router = useRouter();

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  if (!user) return null;

  const initials = (user.name || user.email || "?").trim().charAt(0).toUpperCase();
  const planLabel = subscription?.plan
    ? subscription.plan.charAt(0).toUpperCase() + subscription.plan.slice(1)
    : "Free";
  const status = subscription?.status ?? "none";

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((o) => !o)}
        className="flex items-center gap-2 rounded-lg border border-border bg-surface-2 py-1.5 pl-1.5 pr-2.5 transition hover:border-border-strong"
      >
        {user.picture ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={user.picture} alt="" className="h-7 w-7 rounded-md object-cover" />
        ) : (
          <span className="flex h-7 w-7 items-center justify-center rounded-md bg-accent-soft text-xs font-semibold text-accent">
            {initials}
          </span>
        )}
        <span className="hidden text-left leading-tight sm:block">
          <span className="block max-w-[10rem] truncate text-xs font-semibold">{user.name || user.email}</span>
          <span className="block text-[10px] text-muted">
            {planLabel} · {status}
          </span>
        </span>
        <svg viewBox="0 0 24 24" className="h-3.5 w-3.5 text-muted" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>

      {open && (
        <div className="card absolute right-0 z-40 mt-2 w-60 p-1.5">
          <div className="border-b border-border px-3 py-2.5">
            <p className="truncate text-sm font-semibold">{user.name || "Account"}</p>
            <p className="truncate text-xs text-muted">{user.email}</p>
          </div>
          <nav className="flex flex-col py-1 text-sm">
            <Link href="/" onClick={() => setOpen(false)} className="rounded-md px-3 py-2 text-muted transition hover:bg-surface-2 hover:text-foreground">
              Dashboard
            </Link>
            <Link href="/pricing" onClick={() => setOpen(false)} className="rounded-md px-3 py-2 text-muted transition hover:bg-surface-2 hover:text-foreground">
              Plans &amp; pricing
            </Link>
            <Link href="/billing" onClick={() => setOpen(false)} className="rounded-md px-3 py-2 text-muted transition hover:bg-surface-2 hover:text-foreground">
              Billing &amp; cards
            </Link>
            {user.is_admin && (
              <Link href="/admin" onClick={() => setOpen(false)} className="rounded-md px-3 py-2 text-muted transition hover:bg-surface-2 hover:text-foreground">
                Admin Dashboard
              </Link>
            )}
          </nav>
          <div className="border-t border-border pt-1">
            <button
              onClick={() => {
                logout();
                setOpen(false);
                router.replace("/login");
              }}
              className="w-full rounded-md px-3 py-2 text-left text-sm text-muted transition hover:bg-surface-2 hover:text-foreground"
            >
              Sign out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
