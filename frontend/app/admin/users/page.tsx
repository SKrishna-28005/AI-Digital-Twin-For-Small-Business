"use client";

import { useCallback, useEffect, useState } from "react";
import { adminApi } from "@/lib/api";
import type { AdminUser } from "@/lib/types";

const fmtDate = (iso: string) => new Date(iso).toLocaleDateString();

export default function AdminUsersPage() {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    adminApi.users()
      .then(setUsers)
      .catch((e) => setErr(e instanceof Error ? e.message : "Failed to load users"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    // Initial fetch on mount.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, [load]);

  const toggleAdmin = async (id: number, current: boolean) => {
    try {
      await adminApi.updateUser(id, { is_admin: !current });
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Update failed");
    }
  };

  const toggleActive = async (id: number, current: boolean) => {
    try {
      await adminApi.updateUser(id, { is_active: !current });
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Update failed");
    }
  };

  if (loading && users.length === 0) {
    return <div className="text-sm text-muted">Loading users...</div>;
  }

  return (
    <div>
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold tracking-tight">User Management</h2>
      </div>
      {err && <div className="mt-4 rounded border px-4 py-2 text-sm text-red-500 bg-red-500/10 border-red-500/20">{err}</div>}

      <div className="mt-8 card p-0 border-white/5 shadow-xl relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
        <div className="relative z-10 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="text-muted border-b border-white/5 bg-white/5">
                <th className="p-4 font-medium">ID</th>
                <th className="p-4 font-medium">Email</th>
                <th className="p-4 font-medium">Role</th>
                <th className="p-4 font-medium">Status</th>
                <th className="p-4 font-medium">Joined</th>
                <th className="p-4 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-b border-white/5 last:border-0 hover:bg-white/[0.02] transition-colors">
                  <td className="p-4">{u.id}</td>
                  <td className="p-4">
                    <div className="font-medium">{u.email}</div>
                    <div className="text-xs text-muted">{u.name || "No name"}</div>
                  </td>
                  <td className="p-4">
                    <span className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ${u.is_admin ? "bg-blue-500/10 text-blue-400" : "bg-white/10 text-muted"}`}>
                      {u.is_admin ? "Admin" : "Client"}
                    </span>
                  </td>
                  <td className="p-4">
                    <span className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ${u.is_active ? "bg-green-500/10 text-green-400" : "bg-red-500/10 text-red-400"}`}>
                      {u.is_active ? "Active" : "Disabled"}
                    </span>
                  </td>
                  <td className="p-4 text-muted">{fmtDate(u.created_at)}</td>
                  <td className="p-4 text-right flex justify-end gap-2">
                    <button 
                      onClick={() => toggleAdmin(u.id, u.is_admin)} 
                      className="btn btn-outline text-xs px-2 py-1 h-auto min-h-0"
                    >
                      {u.is_admin ? "Revoke Admin" : "Make Admin"}
                    </button>
                    <button 
                      onClick={() => toggleActive(u.id, u.is_active)} 
                      className={`btn text-xs px-2 py-1 h-auto min-h-0 ${u.is_active ? "btn-outline text-red-400 hover:text-red-300" : "btn-primary"}`}
                    >
                      {u.is_active ? "Disable" : "Enable"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
