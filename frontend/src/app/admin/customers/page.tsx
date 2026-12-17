"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Check, Search, UserPlus, Users, X } from "lucide-react";

import { PriorityPill, StatusPill } from "@/components/badges";
import { useApp } from "@/components/providers";
import { ApiError, apiRequest, formatDateTime } from "@/lib/api";
import type { PaginatedResponse, TicketSummary, User } from "@/lib/types";

interface CustomerDetailPayload {
  customer: User;
  ticket_counts: {
    total: number;
    open_count: number;
    resolved_count: number;
  };
  tickets: TicketSummary[];
}

function AdminCustomersContent() {
  const searchParams = useSearchParams();
  const { notify, refreshAuth } = useApp();

  const [q, setQ] = useState("");
  const [statusFilter, setStatusFilter] = useState(
    () => searchParams.get("status") || "all"
  );
  const [page, setPage] = useState(1);
  const [data, setData] = useState<PaginatedResponse<User> | null>(null);
  const [loading, setLoading] = useState(true);

  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    company_name: "",
    phone: "",
    password: "",
  });
  const [creating, setCreating] = useState(false);

  const [historyData, setHistoryData] = useState<CustomerDetailPayload | null>(null);

  const loadCustomers = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        status: statusFilter,
        page: String(page),
      });
      if (q.trim()) params.set("q", q.trim());
      const res = await apiRequest<PaginatedResponse<User>>(
        `/api/v1/admin/customers/?${params.toString()}`
      );
      setData(res);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to load customers.", "error");
    } finally {
      setLoading(false);
    }
  }, [q, statusFilter, page, notify]);

  useEffect(() => {
    const t = window.setTimeout(() => void loadCustomers(), 200);
    return () => window.clearTimeout(t);
  }, [loadCustomers]);

  const runAction = async (
    url: string,
    successMsg: string
  ) => {
    try {
      await apiRequest(url, { method: "POST" });
      notify(successMsg, "success");
      await Promise.all([loadCustomers(), refreshAuth()]);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Action failed.", "error");
    }
  };

  const handleCreateCustomer = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      await apiRequest("/api/v1/admin/customers/", {
        method: "POST",
        body: JSON.stringify(createForm),
      });
      notify("Customer account created.", "success");
      setCreateOpen(false);
      setCreateForm({
        first_name: "",
        last_name: "",
        email: "",
        company_name: "",
        phone: "",
        password: "",
      });
      await loadCustomers();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Creation failed.", "error");
    } finally {
      setCreating(false);
    }
  };

  const openHistory = async (custId: number) => {
    try {
      const res = await apiRequest<CustomerDetailPayload>(
        `/api/v1/admin/customers/${custId}/`
      );
      setHistoryData(res);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not load history.", "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Customers</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Approve new customer signups, view ticket histories, and manage accounts.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setCreateOpen(true)}
          className="inline-flex items-center gap-2 rounded-full bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-5 py-2.5 shadow-lg shadow-blue-600/25 cursor-pointer"
        >
          <UserPlus className="w-4 h-4" /> Create Customer
        </button>
      </div>

      <div className="glass-panel rounded-3xl overflow-hidden">
        <div className="p-4 border-b border-white/40 dark:border-white/10 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {[
              { id: "all", label: "All" },
              { id: "pending", label: "Pending Approval" },
              { id: "active", label: "Active" },
              { id: "inactive", label: "Inactive" },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setPage(1);
                  setStatusFilter(tab.id);
                }}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold cursor-pointer ${
                  statusFilter === tab.id ? "bg-blue-600 text-white" : "glass-subtle"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2 glass-input rounded-full px-3.5 py-1.5 w-full sm:w-64">
            <Search className="w-4 h-4 text-slate-400" />
            <input
              value={q}
              onChange={(e) => {
                setPage(1);
                setQ(e.target.value);
              }}
              placeholder="Search name, email, company..."
              className="bg-transparent border-0 outline-none text-sm w-full"
            />
          </div>
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-slate-500">Loading customers...</div>
        ) : !data?.results.length ? (
          <div className="p-12 text-center space-y-2">
            <Users className="w-8 h-8 mx-auto text-slate-400" />
            <div className="font-semibold text-sm">No customers found</div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 border-b border-white/40 dark:border-white/10">
                  <th className="py-3.5 px-6">Customer</th>
                  <th className="py-3.5 px-4">Company</th>
                  <th className="py-3.5 px-4">Tickets</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Joined</th>
                  <th className="py-3.5 px-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/35 dark:divide-white/10 text-sm">
                {data.results.map((cust) => (
                  <tr key={cust.id} className="hover:bg-white/35 dark:hover:bg-white/5">
                    <td className="py-3.5 px-6">
                      <div className="font-semibold">{cust.display_name}</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">
                        {cust.email}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 text-xs text-slate-600 dark:text-slate-300">
                      {cust.company_name || "—"}
                    </td>
                    <td className="py-3.5 px-4 text-xs">{cust.ticket_count ?? 0}</td>
                    <td className="py-3.5 px-4">
                      {!cust.is_active ? (
                        <span className="text-xs px-2.5 py-0.5 rounded-full bg-slate-500/15 text-slate-600 dark:text-slate-300">
                          Inactive
                        </span>
                      ) : !cust.is_approved ? (
                        <span className="text-xs px-2.5 py-0.5 rounded-full bg-amber-500/20 text-amber-800 dark:text-amber-300 font-semibold">
                          Pending Approval
                        </span>
                      ) : (
                        <span className="text-xs px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-700 dark:text-emerald-300">
                          Active
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-xs text-slate-500 dark:text-slate-400">
                      {formatDateTime(cust.date_joined)}
                    </td>
                    <td className="py-3.5 px-6 text-right">
                      <div className="inline-flex gap-2">
                        <button
                          type="button"
                          onClick={() => openHistory(cust.id)}
                          className="rounded-full glass-subtle px-3 py-1.5 text-xs font-medium hover:bg-white/80 cursor-pointer"
                        >
                          History
                        </button>
                        {cust.is_active && !cust.is_approved ? (
                          <>
                            <button
                              type="button"
                              onClick={() =>
                                runAction(
                                  `/api/v1/admin/customers/${cust.id}/approve/`,
                                  `Approved ${cust.display_name}.`
                                )
                              }
                              className="inline-flex items-center gap-1 rounded-full bg-emerald-600 hover:bg-emerald-700 text-white px-3 py-1.5 text-xs font-semibold cursor-pointer"
                            >
                              <Check className="w-3 h-3" /> Approve
                            </button>
                            <button
                              type="button"
                              onClick={() =>
                                runAction(
                                  `/api/v1/admin/customers/${cust.id}/reject/`,
                                  `Rejected ${cust.display_name}.`
                                )
                              }
                              className="rounded-full bg-rose-500/15 text-rose-700 dark:text-rose-300 px-3 py-1.5 text-xs font-semibold cursor-pointer"
                            >
                              Reject
                            </button>
                          </>
                        ) : (
                          <button
                            type="button"
                            onClick={() =>
                              runAction(
                                `/api/v1/admin/customers/${cust.id}/toggle/`,
                                `${cust.display_name} ${
                                  cust.is_active ? "deactivated" : "activated"
                                }.`
                              )
                            }
                            className={`rounded-full px-3 py-1.5 text-xs font-semibold cursor-pointer ${
                              cust.is_active
                                ? "bg-amber-500/15 text-amber-800 dark:text-amber-300"
                                : "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                            }`}
                          >
                            {cust.is_active ? "Deactivate" : "Activate"}
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Create Customer Modal */}
      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div
            className="fixed inset-0 bg-slate-950/35 backdrop-blur-sm"
            onClick={() => setCreateOpen(false)}
          />
          <form
            onSubmit={handleCreateCustomer}
            className="relative w-full max-w-md glass-panel rounded-3xl p-6 space-y-4 shadow-2xl"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold">Create Customer Account</h2>
              <button
                type="button"
                onClick={() => setCreateOpen(false)}
                className="p-1.5 rounded-full glass-subtle cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <input
                required
                placeholder="First name *"
                value={createForm.first_name}
                onChange={(e) => setCreateForm({ ...createForm, first_name: e.target.value })}
                className="rounded-xl px-3 py-2 text-sm glass-input"
              />
              <input
                required
                placeholder="Last name *"
                value={createForm.last_name}
                onChange={(e) => setCreateForm({ ...createForm, last_name: e.target.value })}
                className="rounded-xl px-3 py-2 text-sm glass-input"
              />
            </div>
            <input
              type="email"
              required
              placeholder="Email *"
              value={createForm.email}
              onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
              className="w-full rounded-xl px-3 py-2 text-sm glass-input"
            />
            <div className="grid grid-cols-2 gap-3">
              <input
                placeholder="Company"
                value={createForm.company_name}
                onChange={(e) => setCreateForm({ ...createForm, company_name: e.target.value })}
                className="rounded-xl px-3 py-2 text-sm glass-input"
              />
              <input
                placeholder="Phone"
                value={createForm.phone}
                onChange={(e) => setCreateForm({ ...createForm, phone: e.target.value })}
                className="rounded-xl px-3 py-2 text-sm glass-input"
              />
            </div>
            <input
              type="password"
              required
              minLength={8}
              placeholder="Password (min 8 chars) *"
              value={createForm.password}
              onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
              className="w-full rounded-xl px-3 py-2 text-sm glass-input"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setCreateOpen(false)}
                className="rounded-full glass-subtle px-4 py-2 text-xs font-semibold cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={creating}
                className="rounded-full bg-blue-600 hover:bg-blue-700 text-white px-5 py-2 text-xs font-semibold cursor-pointer"
              >
                {creating ? "Creating..." : "Create Account"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Customer History Modal */}
      {historyData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div
            className="fixed inset-0 bg-slate-950/35 backdrop-blur-sm"
            onClick={() => setHistoryData(null)}
          />
          <div className="relative w-full max-w-2xl glass-panel rounded-3xl p-6 space-y-4 shadow-2xl max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold">{historyData.customer.display_name}</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  {historyData.customer.email} · {historyData.ticket_counts.total} total ticket(s)
                </p>
              </div>
              <button
                type="button"
                onClick={() => setHistoryData(null)}
                className="p-1.5 rounded-full glass-subtle cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {historyData.tickets.length === 0 ? (
              <p className="text-sm text-slate-500 py-6 text-center">
                No tickets submitted by this customer yet.
              </p>
            ) : (
              <div className="divide-y divide-white/40 dark:divide-white/10">
                {historyData.tickets.map((t) => (
                  <div key={t.id} className="py-3 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                        {t.ticket_number}
                      </div>
                      <div className="text-sm font-medium">{t.subject}</div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <PriorityPill priority={t.priority} label={t.priority_display} />
                      <StatusPill status={t.status} label={t.status_display} />
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="flex justify-end">
              <Link
                href={`/admin/tickets?customer=${historyData.customer.id}`}
                className="rounded-full bg-blue-600 text-white px-4 py-2 text-xs font-semibold"
              >
                Open in All Tickets &rarr;
              </Link>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function AdminCustomersWrapper() {
  const searchParams = useSearchParams();
  return <AdminCustomersContent key={searchParams.toString()} />;
}

export default function AdminCustomersPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm">Loading customers...</div>}>
      <AdminCustomersWrapper />
    </Suspense>
  );
}
