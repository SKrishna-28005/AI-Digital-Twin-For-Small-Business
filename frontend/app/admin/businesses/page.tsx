"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { adminApi } from "@/lib/api";
import type { AdminBusiness, AdminUser } from "@/lib/types";

const fmtDate = (iso: string) => new Date(iso).toLocaleDateString();

export default function AdminBusinessesPage() {
  const [businesses, setBusinesses] = useState<AdminBusiness[]>([]);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [createForm, setCreateForm] = useState({
    owner_id: 0,
    name: "",
    store_id: "",
    business_type: "cafe",
    region: "",
    base_price: 5,
    base_marketing_spend: 100,
    base_staff_count: 4,
  });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [b, u] = await Promise.all([adminApi.businesses(), adminApi.users()]);
      setBusinesses(b);
      setUsers(u);
      if (u.length > 0 && createForm.owner_id === 0) {
        setCreateForm((f) => ({ ...f, owner_id: u[0].id }));
      }
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to load businesses");
    } finally {
      setLoading(false);
    }
  }, [createForm.owner_id]);

  useEffect(() => {
    // Initial fetch on mount.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
  }, [load]);

  const handleCreate = async () => {
    if (!createForm.name || !createForm.store_id) {
      setErr("Name and Store ID are required.");
      return;
    }
    try {
      await adminApi.createBusiness(createForm);
      setShowCreate(false);
      setCreateForm({
        owner_id: users[0]?.id || 0,
        name: "",
        store_id: "",
        business_type: "cafe",
        region: "",
        base_price: 5,
        base_marketing_spend: 100,
        base_staff_count: 4,
      });
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to create business");
    }
  };

  const openCreateForUser = (userId: number) => {
    setCreateForm((f) => ({ ...f, owner_id: userId }));
    setShowCreate(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this business? This cannot be undone.")) return;
    try {
      await adminApi.deleteBusiness(id);
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Failed to delete business");
    }
  };

  if (loading && businesses.length === 0) {
    return <div className="text-sm text-muted">Loading businesses...</div>;
  }

  // Find any orphan businesses whose owner is not in users list
  const userEmails = new Set(users.map((u) => u.email));
  const orphanBusinesses = businesses.filter((b) => !userEmails.has(b.owner_email));

  return (
    <div>
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Business Management</h2>
          <p className="text-sm text-muted mt-1">
            Manage client businesses and test digital twin forecasts, grouped by user.
          </p>
        </div>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="btn btn-primary text-sm"
        >
          {showCreate ? "Cancel" : "+ New Business"}
        </button>
      </div>

      {err && (
        <div className="mt-4 rounded border px-4 py-2 text-sm text-red-500 bg-red-500/10 border-red-500/20">
          {err}
        </div>
      )}

      {/* Create form */}
      {showCreate && (
        <div className="mt-6 card p-6 border-white/5 shadow-xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
          <div className="relative z-10">
            <h3 className="text-lg font-semibold mb-4">Create New Business</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-muted mb-1 block">Assigned User / Owner</label>
                <select
                  value={createForm.owner_id}
                  onChange={(e) =>
                    setCreateForm({ ...createForm, owner_id: parseInt(e.target.value) })
                  }
                  className="input w-full"
                >
                  {users.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.name} ({u.email})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs text-muted mb-1 block">Business Name</label>
                <input
                  value={createForm.name}
                  onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })}
                  className="input w-full"
                  placeholder="Downtown Coffee Roasters"
                />
              </div>
              <div>
                <label className="text-xs text-muted mb-1 block">Store ID (Unique Slug)</label>
                <input
                  value={createForm.store_id}
                  onChange={(e) => setCreateForm({ ...createForm, store_id: e.target.value })}
                  className="input w-full"
                  placeholder="downtown_coffee"
                />
              </div>
              <div>
                <label className="text-xs text-muted mb-1 block">Business Type</label>
                <select
                  value={createForm.business_type}
                  onChange={(e) =>
                    setCreateForm({ ...createForm, business_type: e.target.value })
                  }
                  className="input w-full"
                >
                  <option value="cafe">Cafe</option>
                  <option value="restaurant">Restaurant</option>
                  <option value="retail">Retail</option>
                  <option value="salon">Salon</option>
                  <option value="gym">Gym</option>
                  <option value="generic">Generic</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-muted mb-1 block">Region / City</label>
                <input
                  value={createForm.region}
                  onChange={(e) => setCreateForm({ ...createForm, region: e.target.value })}
                  className="input w-full"
                  placeholder="New York, NY"
                />
              </div>
              <div>
                <label className="text-xs text-muted mb-1 block">Base Price ($)</label>
                <input
                  type="number"
                  value={createForm.base_price}
                  onChange={(e) =>
                    setCreateForm({
                      ...createForm,
                      base_price: parseFloat(e.target.value) || 0,
                    })
                  }
                  className="input w-full"
                />
              </div>
              <div>
                <label className="text-xs text-muted mb-1 block">Marketing Spend ($/day)</label>
                <input
                  type="number"
                  value={createForm.base_marketing_spend}
                  onChange={(e) =>
                    setCreateForm({
                      ...createForm,
                      base_marketing_spend: parseFloat(e.target.value) || 0,
                    })
                  }
                  className="input w-full"
                />
              </div>
              <div>
                <label className="text-xs text-muted mb-1 block">Staff Count</label>
                <input
                  type="number"
                  value={createForm.base_staff_count}
                  onChange={(e) =>
                    setCreateForm({
                      ...createForm,
                      base_staff_count: parseInt(e.target.value) || 1,
                    })
                  }
                  className="input w-full"
                />
              </div>
            </div>
            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="btn btn-outline text-sm"
              >
                Cancel
              </button>
              <button onClick={handleCreate} className="btn btn-primary text-sm">
                Create Business
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Businesses Grouped by User */}
      <div className="mt-8 space-y-8">
        {users.map((user) => {
          const userBiz = businesses.filter(
            (b) => b.owner_email === user.email || b.owner_id === user.id
          );

          return (
            <div
              key={user.id}
              className="card p-0 border-white/5 shadow-xl relative overflow-hidden"
            >
              <div className="absolute inset-0 bg-gradient-to-b from-white/[0.03] to-transparent pointer-events-none" />
              <div className="relative z-10">
                {/* User Group Header */}
                <div className="p-4 border-b border-white/5 bg-white/[0.03] flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="h-9 w-9 rounded-full bg-white/10 flex items-center justify-center font-bold text-sm">
                      {user.name ? user.name[0].toUpperCase() : user.email[0].toUpperCase()}
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-base">{user.name}</span>
                        <span
                          className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ${
                            user.is_admin
                              ? "bg-purple-500/20 text-purple-300 border border-purple-500/30"
                              : "bg-white/10 text-muted"
                          }`}
                        >
                          {user.is_admin ? "Admin" : "Client"}
                        </span>
                        <span
                          className={`inline-flex items-center rounded px-2 py-0.5 text-xs font-medium ${
                            user.is_active
                              ? "bg-emerald-500/10 text-emerald-400"
                              : "bg-red-500/10 text-red-400"
                          }`}
                        >
                          {user.is_active ? "Active" : "Disabled"}
                        </span>
                      </div>
                      <p className="text-xs text-muted">{user.email}</p>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <span className="text-xs bg-white/5 px-2.5 py-1 rounded-md text-muted border border-white/5">
                      {userBiz.length} {userBiz.length === 1 ? "Business" : "Businesses"}
                    </span>
                    <button
                      onClick={() => openCreateForUser(user.id)}
                      className="btn btn-outline text-xs px-2.5 py-1 h-auto min-h-0"
                    >
                      + Add Business for {user.name.split(" ")[0]}
                    </button>
                  </div>
                </div>

                {/* Businesses List */}
                {userBiz.length === 0 ? (
                  <div className="p-8 text-center text-sm text-muted">
                    No businesses registered under this user yet.
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="text-muted border-b border-white/5 bg-white/[0.01]">
                          <th className="p-4 font-medium">Business Name & ID</th>
                          <th className="p-4 font-medium">Type</th>
                          <th className="p-4 font-medium">Region</th>
                          <th className="p-4 font-medium">Price</th>
                          <th className="p-4 font-medium">Marketing</th>
                          <th className="p-4 font-medium">Staff</th>
                          <th className="p-4 font-medium">Created</th>
                          <th className="p-4 font-medium text-right">Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {userBiz.map((b) => (
                          <tr
                            key={b.id}
                            className="border-b border-white/5 last:border-0 hover:bg-white/[0.02] transition-colors"
                          >
                            <td className="p-4">
                              <div className="font-medium text-foreground">{b.name}</div>
                              <div className="text-xs font-mono text-muted">{b.store_id}</div>
                            </td>
                            <td className="p-4">
                              <span className="inline-flex items-center rounded px-2 py-0.5 text-xs font-medium bg-white/10 text-foreground capitalize">
                                {b.business_type}
                              </span>
                            </td>
                            <td className="p-4 text-muted">{b.region || "—"}</td>
                            <td className="p-4">${b.base_price}</td>
                            <td className="p-4">${b.base_marketing_spend}/day</td>
                            <td className="p-4">{b.base_staff_count} staff</td>
                            <td className="p-4 text-muted">{fmtDate(b.created_at)}</td>
                            <td className="p-4 text-right">
                              <div className="flex items-center justify-end gap-2">
                                <Link
                                  href={`/?store=${encodeURIComponent(b.store_id)}`}
                                  className="btn btn-outline text-xs px-2.5 py-1 h-auto min-h-0 text-cyan-400 hover:text-cyan-300"
                                >
                                  Forecast / Prediction
                                </Link>
                                <button
                                  onClick={() => handleDelete(b.id)}
                                  className="btn btn-outline text-xs px-2 py-1 h-auto min-h-0 text-red-400 hover:text-red-300"
                                >
                                  Delete
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {/* Orphan Businesses if any */}
        {orphanBusinesses.length > 0 && (
          <div className="card p-0 border-white/5 shadow-xl relative overflow-hidden">
            <div className="p-4 border-b border-white/5 bg-white/[0.02]">
              <h3 className="font-semibold text-amber-400">Other / Unassigned Businesses</h3>
              <p className="text-xs text-muted">
                These businesses do not match an existing active user account.
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="text-muted border-b border-white/5">
                    <th className="p-4 font-medium">Name</th>
                    <th className="p-4 font-medium">Owner Email</th>
                    <th className="p-4 font-medium">Type</th>
                    <th className="p-4 font-medium text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {orphanBusinesses.map((b) => (
                    <tr key={b.id} className="border-b border-white/5 last:border-0">
                      <td className="p-4 font-medium">{b.name}</td>
                      <td className="p-4 text-muted">{b.owner_email || "None"}</td>
                      <td className="p-4 capitalize">{b.business_type}</td>
                      <td className="p-4 text-right">
                        <button
                          onClick={() => handleDelete(b.id)}
                          className="btn btn-outline text-xs px-2 py-1 h-auto min-h-0 text-red-400"
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
