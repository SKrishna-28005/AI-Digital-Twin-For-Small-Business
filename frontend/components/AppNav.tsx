"use client";

import Link from "next/link";

import { useAuth } from "@/lib/auth";
import UserMenu from "@/components/UserMenu";

export default function AppNav({ active }: { active?: string }) {
  const { user } = useAuth();

  const links = [
    { href: "/", label: "Dashboard", key: "dashboard" },
    { href: "/pricing", label: "Plans", key: "pricing" },
    { href: "/billing", label: "Billing", key: "billing" },
    ...(user?.is_admin ? [{ href: "/admin", label: "Admin", key: "admin" }] : []),
  ];
  return (
    <header className="sticky top-0 z-30 border-b border-white/5 bg-background/80 backdrop-blur-xl">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3.5">
        <Link href="/" className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/10 bg-gradient-to-b from-surface to-surface-2 shadow-inner">
            <svg viewBox="0 0 24 24" className="h-5 w-5 text-foreground" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="5" r="2.4" />
              <circle cx="5" cy="18" r="2.4" />
              <circle cx="19" cy="18" r="2.4" />
              <path d="M12 7.4 6.6 15.9M12 7.4l5.4 8.5M7.4 18h9.2" />
            </svg>
          </div>
          <div className="leading-tight">
            <h1 className="text-sm font-semibold tracking-tight">
              AI Digital Twin <span className="text-muted">for Small Businesses</span>
            </h1>
          </div>
        </Link>

        <div className="flex items-center gap-4">
          <nav className="hidden items-center gap-1 text-sm md:flex">
            {links.map((l) => (
              <Link
                key={l.key}
                href={l.href}
                className={`rounded-md px-3 py-1.5 transition ${
                  active === l.key
                    ? "bg-surface-2 text-foreground"
                    : "text-muted hover:text-foreground"
                }`}
              >
                {l.label}
              </Link>
            ))}
          </nav>
          <UserMenu />
        </div>
      </div>
    </header>
  );
}
