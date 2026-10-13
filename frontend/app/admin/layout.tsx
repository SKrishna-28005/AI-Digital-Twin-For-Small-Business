"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth";
import AppNav from "@/components/AppNav";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user, loading } = useAuth();

  if (loading) {
    return <div className="min-h-screen text-muted p-16">Loading Admin...</div>;
  }
  
  if (!user || !user.is_admin) {
    return (
      <div className="min-h-screen p-16 text-center">
        <h2 className="text-xl font-bold">Access Denied</h2>
        <p className="text-muted mt-2">You must be an administrator to view this page.</p>
        <Link href="/" className="btn btn-primary mt-4 inline-block">Return Home</Link>
      </div>
    );
  }

  const nav = [
    { name: "Dashboard", href: "/admin" },
    { name: "Users", href: "/admin/users" },
    { name: "Businesses", href: "/admin/businesses" },
    { name: "Billing", href: "/admin/billing" },
    { name: "Settings", href: "/admin/settings" },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      <AppNav active="admin" />
      <div className="flex flex-1 max-w-7xl mx-auto w-full px-4 py-8 gap-8">
        {/* Sidebar */}
        <aside className="w-64 shrink-0">
          <nav className="flex flex-col gap-2">
            {nav.map((item) => {
              const active = pathname === item.href || pathname.startsWith(item.href + "/");
              return (
                <Link
                  key={item.name}
                  href={item.href}
                  className={`px-4 py-2.5 rounded-lg text-sm transition font-medium ${
                    active 
                      ? "bg-white/10 text-foreground border border-white/10" 
                      : "text-muted hover:bg-white/5 hover:text-foreground"
                  }`}
                >
                  {item.name}
                </Link>
              );
            })}
          </nav>
        </aside>

        {/* Content */}
        <main className="flex-1 min-w-0">
          {children}
        </main>
      </div>
    </div>
  );
}
