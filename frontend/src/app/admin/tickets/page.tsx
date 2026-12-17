"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Download, Inbox, Search } from "lucide-react";

import { getTicketAttentionHighlight, PriorityPill, StatusPill } from "@/components/badges";
import { useApp } from "@/components/providers";
import { TicketDrawer } from "@/components/ticket-drawer";
import { ApiError, apiRequest, formatDateTime } from "@/lib/api";
import type { Application, PaginatedResponse, TicketSummary, User } from "@/lib/types";

function AdminTicketsContent() {
  const searchParams = useSearchParams();
  const { notify, refreshAuth } = useApp();

  const [q, setQ] = useState(() => searchParams.get("q") || "");
  const [application, setApplication] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [category, setCategory] = useState("");
  const [customer, setCustomer] = useState(() => searchParams.get("customer") || "");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [sort, setSort] = useState("-created_at");
  const [page, setPage] = useState(1);

  const [apps, setApps] = useState<Application[]>([]);
  const [customers, setCustomers] = useState<User[]>([]);
  const [data, setData] = useState<PaginatedResponse<TicketSummary> | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedTicket, setSelectedTicket] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<Application[]>("/api/v1/admin/applications/")
      .then(setApps)
      .catch(() => {});
    apiRequest<PaginatedResponse<User>>("/api/v1/admin/customers/")
      .then((res) => setCustomers(res.results))
      .catch(() => {});
  }, []);

  const buildQuery = useCallback(() => {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (application) params.set("application", application);
    if (status) params.set("status", status);
    if (priority) params.set("priority", priority);
    if (category) params.set("category", category);
    if (customer) params.set("customer", customer);
    if (dateFrom) params.set("date_from", dateFrom);
    if (dateTo) params.set("date_to", dateTo);
    if (sort) params.set("sort", sort);
    params.set("page", String(page));
    return params.toString();
  }, [q, application, status, priority, category, customer, dateFrom, dateTo, sort, page]);

  const loadTickets = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<PaginatedResponse<TicketSummary>>(
        `/api/v1/admin/tickets/?${buildQuery()}`
      );
      setData(res);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to load tickets.", "error");
    } finally {
      setLoading(false);
    }
  }, [buildQuery, notify]);

  useEffect(() => {
    const t = window.setTimeout(() => void loadTickets(), 200);
    return () => window.clearTimeout(t);
  }, [loadTickets]);

  const totalPages = data ? Math.max(1, Math.ceil(data.count / 20)) : 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">All Tickets</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Click any ticket to update status, add internal notes, or reply in the slide-over drawer.
          </p>
        </div>
        <a
          href={`/dashboard/admin/tickets/export.csv?${buildQuery()}`}
          className="inline-flex items-center gap-2 rounded-full glass-panel px-4 py-2 text-xs font-semibold hover:bg-white/80 dark:hover:bg-white/15"
        >
          <Download className="w-3.5 h-3.5" /> Export CSV
        </a>
      </div>

      <div className="glass-panel rounded-3xl overflow-hidden">
        <div className="p-4 border-b border-white/40 dark:border-white/10 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
          <div className="flex items-center gap-2 glass-input rounded-xl px-3 py-2 lg:col-span-2">
            <Search className="w-4 h-4 text-slate-400 shrink-0" />
            <input
              value={q}
              onChange={(e) => {
                setPage(1);
                setQ(e.target.value);
              }}
              placeholder="Ticket #, subject, or customer..."
              className="bg-transparent border-0 outline-none text-sm w-full"
            />
          </div>
          <select
            value={application}
            onChange={(e) => {
              setPage(1);
              setApplication(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
          >
            <option value="">All applications</option>
            {apps.map((app) => (
              <option key={app.id} value={app.slug}>
                {app.name}
              </option>
            ))}
          </select>
          <select
            value={status}
            onChange={(e) => {
              setPage(1);
              setStatus(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
          >
            <option value="">All statuses</option>
            <option value="new">New</option>
            <option value="acknowledged">Acknowledged</option>
            <option value="in_progress">In Progress</option>
            <option value="waiting_for_user">Waiting for User</option>
            <option value="fixed">Fixed</option>
            <option value="closed">Closed</option>
            <option value="rejected">Rejected</option>
            <option value="reopened">Reopened</option>
          </select>
          <select
            value={priority}
            onChange={(e) => {
              setPage(1);
              setPriority(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
          >
            <option value="">All priorities</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>

          <select
            value={customer}
            onChange={(e) => {
              setPage(1);
              setCustomer(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
          >
            <option value="">All customers</option>
            {customers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.display_name}
              </option>
            ))}
          </select>
          <select
            value={category}
            onChange={(e) => {
              setPage(1);
              setCategory(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
          >
            <option value="">All categories</option>
            <option value="bug">Bug</option>
            <option value="error">Error</option>
            <option value="feature_request">Feature Request</option>
            <option value="general_support">General Support</option>
          </select>
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => {
              setPage(1);
              setDateFrom(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
            title="From date"
          />
          <input
            type="date"
            value={dateTo}
            onChange={(e) => {
              setPage(1);
              setDateTo(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
            title="To date"
          />
          <select
            value={sort}
            onChange={(e) => {
              setPage(1);
              setSort(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
          >
            <option value="-created_at">Sort: Newest</option>
            <option value="created_at">Sort: Oldest</option>
            <option value="-updated_at">Sort: Recently updated</option>
            <option value="highest_priority">Sort: Highest priority</option>
          </select>
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-slate-500">Loading tickets...</div>
        ) : !data?.results.length ? (
          <div className="p-12 text-center space-y-2">
            <Inbox className="w-8 h-8 mx-auto text-slate-400" />
            <div className="font-semibold text-sm">No matching tickets</div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 border-b border-white/40 dark:border-white/10">
                  <th className="py-3.5 px-5">Ticket</th>
                  <th className="py-3.5 px-4">Customer</th>
                  <th className="py-3.5 px-4">Application</th>
                  <th className="py-3.5 px-4">Priority</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-5 text-right">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/35 dark:divide-white/10 text-sm">
                {data.results.map((t) => {
                  const hl = getTicketAttentionHighlight(t);
                  return (
                    <tr
                      key={t.id}
                      onClick={() => setSelectedTicket(t.ticket_number)}
                      className={`cursor-pointer transition-colors ${hl.rowClass}`}
                    >
                      <td className="py-3.5 px-5">
                        <div className="flex flex-wrap items-center gap-2">
                          {hl.active && (
                            <span
                              className={`w-2 h-2 rounded-full shrink-0 ${hl.dotClass}`}
                              title={hl.label}
                            />
                          )}
                          <span className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                            {t.ticket_number}
                          </span>
                          {hl.pillText && (
                            <span
                              className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold border ${hl.pillClass}`}
                            >
                              {hl.pillText}
                            </span>
                          )}
                        </div>
                        <div className={`truncate max-w-xs ${hl.active ? "font-semibold" : "font-medium"}`}>
                          {t.subject}
                        </div>
                      </td>
                      <td className="py-3.5 px-4 text-xs">
                        <div className="font-semibold">{t.customer_name}</div>
                        <div className="text-slate-500 dark:text-slate-400">{t.customer_email}</div>
                      </td>
                      <td className="py-3.5 px-4 text-xs">
                        <div>{t.application_name}</div>
                        {t.app_version && (
                          <div className="text-slate-500 dark:text-slate-400">v{t.app_version}</div>
                        )}
                      </td>
                      <td className="py-3.5 px-4">
                        <PriorityPill priority={t.priority} label={t.priority_display} />
                      </td>
                      <td className="py-3.5 px-4">
                        <StatusPill status={t.status} label={t.status_display} />
                      </td>
                      <td className="py-3.5 px-5 text-right text-xs text-slate-500 dark:text-slate-400">
                        {formatDateTime(t.created_at)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {data && totalPages > 1 && (
          <div className="px-5 py-3.5 border-t border-white/40 dark:border-white/10 flex items-center justify-between text-xs">
            <span className="text-slate-500">
              Page {page} of {totalPages} ({data.count} total)
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="px-3 py-1 rounded-full glass-subtle disabled:opacity-40 cursor-pointer"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1 rounded-full glass-subtle disabled:opacity-40 cursor-pointer"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>

      <TicketDrawer
        ticketNumber={selectedTicket}
        mode="admin"
        onClose={() => setSelectedTicket(null)}
        onUpdated={() => {
          void loadTickets();
          void refreshAuth();
        }}
      />
    </div>
  );
}

function AdminTicketsWrapper() {
  const searchParams = useSearchParams();
  return <AdminTicketsContent key={searchParams.toString()} />;
}

export default function AdminTicketsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm">Loading tickets...</div>}>
      <AdminTicketsWrapper />
    </Suspense>
  );
}
