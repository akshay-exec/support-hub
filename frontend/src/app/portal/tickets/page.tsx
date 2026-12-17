"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { PlusCircle, Search, Ticket } from "lucide-react";

import { PriorityPill, StatusPill } from "@/components/badges";
import { useApp } from "@/components/providers";
import { TicketDrawer } from "@/components/ticket-drawer";
import { ApiError, apiRequest, formatDateTime } from "@/lib/api";
import type { Application, PaginatedResponse, TicketSummary } from "@/lib/types";

function CustomerTicketsContent() {
  const searchParams = useSearchParams();
  const { notify } = useApp();

  const [q, setQ] = useState(() => searchParams.get("q") || "");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [category, setCategory] = useState("");
  const [application, setApplication] = useState("");
  const [sort, setSort] = useState("-created_at");
  const [page, setPage] = useState(1);

  const [apps, setApps] = useState<Application[]>([]);
  const [data, setData] = useState<PaginatedResponse<TicketSummary> | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedTicket, setSelectedTicket] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<Application[]>("/api/v1/applications/")
      .then(setApps)
      .catch(() => {});
  }, []);

  const loadTickets = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (q.trim()) params.set("q", q.trim());
      if (status) params.set("status", status);
      if (priority) params.set("priority", priority);
      if (category) params.set("category", category);
      if (application) params.set("application", application);
      if (sort) params.set("sort", sort);
      params.set("page", String(page));

      const res = await apiRequest<PaginatedResponse<TicketSummary>>(
        `/api/v1/tickets/?${params.toString()}`
      );
      setData(res);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to load tickets.", "error");
    } finally {
      setLoading(false);
    }
  }, [q, status, priority, category, application, sort, page, notify]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadTickets();
    }, 200);
    return () => window.clearTimeout(timer);
  }, [loadTickets]);

  const totalPages = data ? Math.max(1, Math.ceil(data.count / 15)) : 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">My Tickets</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Click any ticket to view details, reply, or upload files in the slide-over panel.
          </p>
        </div>
        <Link
          href="/portal/tickets/new"
          className="inline-flex items-center gap-2 rounded-full bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-5 py-2.5 shadow-lg shadow-blue-600/25"
        >
          <PlusCircle className="w-4 h-4" />
          Submit New Ticket
        </Link>
      </div>

      <div className="glass-panel rounded-3xl overflow-hidden">
        <div className="p-4 border-b border-white/40 dark:border-white/10 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-2.5">
          <div className="flex items-center gap-2 glass-input rounded-xl px-3 py-2 lg:col-span-2">
            <Search className="w-4 h-4 text-slate-400 shrink-0" />
            <input
              type="text"
              value={q}
              onChange={(e) => {
                setPage(1);
                setQ(e.target.value);
              }}
              placeholder="Search ticket # or subject..."
              className="bg-transparent border-0 outline-none text-sm w-full"
            />
          </div>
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
            value={sort}
            onChange={(e) => {
              setPage(1);
              setSort(e.target.value);
            }}
            className="rounded-xl px-3 py-2 text-sm glass-input"
          >
            <option value="-created_at">Newest first</option>
            <option value="created_at">Oldest first</option>
            <option value="-updated_at">Recently updated</option>
            <option value="highest_priority">Highest priority</option>
          </select>
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-slate-500">Loading tickets...</div>
        ) : !data?.results.length ? (
          <div className="p-12 text-center space-y-3">
            <Ticket className="w-8 h-8 mx-auto text-slate-400" />
            <div className="font-semibold text-sm">No matching tickets</div>
            <button
              type="button"
              onClick={() => {
                setQ("");
                setStatus("");
                setPriority("");
                setCategory("");
                setApplication("");
              }}
              className="rounded-full glass-subtle px-4 py-1.5 text-xs font-medium cursor-pointer"
            >
              Reset Filters
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 border-b border-white/40 dark:border-white/10">
                  <th className="py-3.5 px-5">Ticket</th>
                  <th className="py-3.5 px-4">Application</th>
                  <th className="py-3.5 px-4">Category</th>
                  <th className="py-3.5 px-4">Priority</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-5 text-right">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/35 dark:divide-white/10 text-sm">
                {data.results.map((t) => (
                  <tr
                    key={t.id}
                    onClick={() => setSelectedTicket(t.ticket_number)}
                    className="hover:bg-white/45 dark:hover:bg-white/5 cursor-pointer transition-colors"
                  >
                    <td className="py-3.5 px-5">
                      <div className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                        {t.ticket_number}
                      </div>
                      <div className="font-medium truncate max-w-xs">{t.subject}</div>
                    </td>
                    <td className="py-3.5 px-4 text-xs">
                      <div className="font-medium">{t.application_name}</div>
                      {t.app_version && (
                        <div className="text-slate-500 dark:text-slate-400">v{t.app_version}</div>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-xs text-slate-600 dark:text-slate-300">
                      {t.category_display}
                    </td>
                    <td className="py-3.5 px-4">
                      <PriorityPill priority={t.priority} label={t.priority_display} />
                    </td>
                    <td className="py-3.5 px-4">
                      <StatusPill status={t.status} label={t.status_display} />
                    </td>
                    <td className="py-3.5 px-5 text-right text-xs text-slate-500 dark:text-slate-400">
                      {formatDateTime(t.updated_at)}
                    </td>
                  </tr>
                ))}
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
        mode="customer"
        onClose={() => setSelectedTicket(null)}
        onUpdated={() => void loadTickets()}
      />
    </div>
  );
}

function CustomerTicketsWrapper() {
  const searchParams = useSearchParams();
  return <CustomerTicketsContent key={searchParams.toString()} />;
}

export default function CustomerTicketsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm">Loading tickets...</div>}>
      <CustomerTicketsWrapper />
    </Suspense>
  );
}
